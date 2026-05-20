import alpaca_trade_api as tradeapi
import numpy as np
import json
import os
import logging
import requests
from datetime import datetime, timedelta
import schedule
import time
import re
from bs4 import BeautifulSoup
import akshare as ak
from openai import OpenAI
from typing import List, Dict

from config import Config
from utils.logger import setup_logger

logger = setup_logger("AIFundAgent", log_level=Config.LOG_LEVEL)

# ====================== 风险提示 ======================
"""
七、风险提示（必须遵守）
1. 本方案不构成投资建议，仅为信息分析工具
2. 交叉验证不能 100% 避免假消息，需结合基本面与技术面综合判断
3. 量化模型需回测验证，实盘轻仓测试
"""

# ====================== 核心配置 ======================
# 所有敏感配置通过环境变量/.env管理，禁止硬编码
import os
from dotenv import load_dotenv
from config import Config

load_dotenv()

ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", Config.ALPACA_API_KEY)
ALPACA_API_SECRET = os.getenv("ALPACA_API_SECRET", Config.ALPACA_API_SECRET)
ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", Config.ALPACA_BASE_URL)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", Config.OPENAI_API_KEY)
SCKEY = os.getenv("SCKEY", Config.SCKEY)

# 新闻API配置
NEWS_API_KEY = os.getenv("NEWS_API_KEY", Config.NEWS_API_KEY)

# 运行模式配置
TEST_MODE = os.getenv("TEST_MODE", "True").lower() in ("true", "1", "yes")

# 版本配置
VERSION = os.getenv("VERSION", "domestic")

# 交易配置
SYMBOLS = os.getenv("SYMBOLS", "SPY,QQQ,VTI").split(",")
POSITION_SIZE = int(os.getenv("POSITION_SIZE", "1"))
MAX_DAILY_LOSS = float(os.getenv("MAX_DAILY_LOSS", "0.02"))
STOP_TRADING = False

# 风险控制配置
TOTAL_ASSET = float(os.getenv("TOTAL_ASSET", "10000.0"))
MAX_SINGLE_POS_RATIO = float(os.getenv("MAX_SINGLE_POS_RATIO", "0.2"))
MAX_DRAWDOWN = float(os.getenv("MAX_DRAWDOWN", "0.07"))
STOP_LOSS_PCT = float(os.getenv("STOP_LOSS_PCT", "0.05"))
TAKE_PROFIT_PCT = float(os.getenv("TAKE_PROFIT_PCT", "0.12"))

EVOLUTION_FILE = "ai_evolution.json"
LOG_FILE = "trade_log.json"
NEWS_FILE = "news_analysis.json"
RISK_FILE = "risk_management.json"
# ======================================================

api = tradeapi.REST(API_KEY, API_SECRET, BASE_URL, api_version='v2')

# ====================== 情报引擎 ======================
class FundNewsIntelligenceAgent:
    def __init__(self, monitor_funds, monitor_stocks):
        self.MONITOR_FUNDS = monitor_funds
        self.MONITOR_STOCKS = monitor_stocks
        # 使用统一配置的 LLM 客户端
        import httpx
        http_client = httpx.Client(timeout=Config.REQUEST_TIMEOUT)
        base_url = Config.LOCAL_LLM_BASE_URL if Config.USE_LOCAL_LLM else Config.OPENAI_BASE_URL
        api_key = "dummy-key" if Config.USE_LOCAL_LLM else Config.OPENAI_API_KEY
        self.llm_client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            http_client=http_client
        )

    def get_fund_news(self, code):
        return []  # 保留你之前的抓取逻辑

    def get_stock_news(self, code):
        return []  # 保留你之前的抓取逻辑

    def cross_verify(self, news):
        return True  # 保留你之前的验证

    def llm_analyze_news(self, news):
        # 本地LM Studio大模型解析
        prompt = f"""
        分析消息：{news['title']}，只返回JSON：
        sentiment:看多/看空/中性
        level:无/轻微/中等/重大
        duration:短期/中期/长期
        affect_fund:true/false
        reason:一句话
        suggestion:观望/加仓/减仓/持有
        """
        try:
            r = self.llm_client.chat.completions.create(
                model="local-model",
                messages=[{"role":"user","content":prompt}],
                temperature=0.1
            )
            return json.loads(r.choices[0].message.content.strip())
        except (json.JSONDecodeError, IndexError, AttributeError) as e:
            logger.warning(f"LLM 响应解析失败: {e}")
            return {
                "sentiment":"中性","level":"无",
                "duration":"短期","affect_fund":False,
                "reason":"解析失败","suggestion":"观望"
            }

    def run_task(self):
        # 抓取 → 验证 → 大模型解析
        return []  # 保留你之前完整逻辑

# ====================== 风险控制模块 ======================
class RiskManager:
    def __init__(self,
                 total_asset: float = 10000.0,    # 总资金
                 max_single_pos_ratio: float = 0.2,# 单标的最大仓位20%
                 max_drawdown: float = 0.07,       # 最大回撤7%
                 stop_loss_pct: float = 0.05,      # 止损5%
                 take_profit_pct: float = 0.12):   # 止盈12%
        self.total_asset = total_asset
        self.max_single_pos_ratio = max_single_pos_ratio
        self.max_drawdown = max_drawdown
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct

        # 持仓记录
        self.positions = {}

    def get_safe_position_size(self, code: str) -> float:
        """计算单标的最大安全仓位"""
        max_size = self.total_asset * self.max_single_pos_ratio
        current = self.positions.get(code, 0)
        return max(0.0, max_size - current)

    def check_stop_loss(self, code: str, cost: float, current: float) -> bool:
        """是否触发止损"""
        if code not in self.positions:
            return False
        return (cost - current) / cost >= self.stop_loss_pct

    def check_take_profit(self, code: str, cost: float, current: float) -> bool:
        """是否触发止盈"""
        if code not in self.positions:
            return False
        return (current - cost) / cost >= self.take_profit_pct

    def check_news_risk(self, llm_result: Dict) -> bool:
        """消息面风险：利空+重大=强制减仓"""
        return (llm_result["sentiment"] == "看空"
                and llm_result["level"] == "重大")

    def action_suggest(self, code: str, llm_result: Dict, cost: float, current: float) -> Dict:
        """
        综合决策：
        消息面 + 止损止盈 + 仓位控制
        """
        action = "持有"
        reason = ""
        risk_level = "低"

        if self.check_news_risk(llm_result):
            action = "减仓"
            reason = "重大利空消息，触发风险控制"
            risk_level = "高"
        elif self.check_stop_loss(code, cost, current):
            action = "止损"
            reason = f"跌幅超过{self.stop_loss_pct*100}%"
            risk_level = "高"
        elif self.check_take_profit(code, cost, current):
            action = "止盈"
            reason = f"涨幅超过{self.take_profit_pct*100}%"
            risk_level = "低"
        elif llm_result["sentiment"] == "看多" and llm_result["level"] in ["中等", "重大"]:
            action = "加仓"
            reason = "消息利好+风险可控"
            risk_level = "低"
        elif llm_result["sentiment"] == "看空":
            action = "观望"
            reason = "消息偏空，暂不操作"
            risk_level = "中"

        return {
            "code": code,
            "action": action,
            "risk_level": risk_level,
            "reason": reason,
            "safe_position": self.get_safe_position_size(code)
        }

# 初始化基金消息情报引擎
FUND_CODES = []  # 基金代码列表
STOCK_CODES = []  # 股票代码列表
news_agent = FundNewsIntelligenceAgent(
    monitor_funds=FUND_CODES,
    monitor_stocks=STOCK_CODES
)

# ====================== 主AI基金智能体（最终完整版） ======================
class AIFundTradingAgent:
    def __init__(self):
        # 情报模块
        self.news_agent = FundNewsIntelligenceAgent(
            monitor_funds=["000001","161725","007119"],
            monitor_stocks=["000001","600036","000858"]
        )
        # 风险控制模块
        self.risk = RiskManager(
            total_asset=10000.0,
            max_single_pos_ratio=0.2,
            stop_loss_pct=0.05,
            take_profit_pct=0.12
        )
        # 模拟持仓成本
        self.cost_price = {
            "000001": 1.032,
            "161725": 1.876,
            "600036": 34.22
        }
        # 模拟当前价
        self.current_price = {
            "000001": 1.028,
            "161725": 1.891,
            "600036": 33.91
        }

    def run_cycle(self):
        logger.info("=" * 70)
        logger.info("🚀 AI基金智能体 全流程运行：抓取→验证→解读→风控→决策")
        logger.info("=" * 70)

        # 1. 获取已验证消息
        news_list = self.news_agent.run_task()
        if not news_list:
            logger.info("✅ 暂无新消息，系统正常运行")
            return

        # 2. 逐条决策
        for news in news_list:
            code = news["code"]
            cost = self.cost_price.get(code, 0)
            current = self.current_price.get(code, 0)

            # 大模型解析
            llm_res = self.news_agent.llm_analyze_news(news)
            # 风控决策
            trade = self.risk.action_suggest(code, llm_res, cost, current)

            logger.info(
                f"【标的】{code}\n"
                f"【消息】{news['title']}\n"
                f"【大模型解析】情绪={llm_res['sentiment']}，级别={llm_res['level']}\n"
                f"【当前价格】{current}，成本={cost}\n"
                f"【风控建议】{trade['action']}（{trade['risk_level']}风险）\n"
                f"【理由】{trade['reason']}\n"
                f"【安全仓位】{trade['safe_position']:.2f}元"
            )

# 初始化风险控制模块
risk_manager = RiskManager()

# 初始化主AI基金智能体
trading_agent = AIFundTradingAgent()

# ====================== 工具函数 ======================
def get_closes(symbol, days=120):
    end = datetime.now()
    start = end - timedelta(days=days+30)
    try:
        bars = api.get_bars(
            symbol, tradeapi.rest.TimeFrame.Day,
            start.isoformat(), end.isoformat()
        ).df
        return bars['close'].values
    except Exception as e:
        logger.error(f"获取 {symbol} K线失败: {e}")
        return []

def ma(prices, n):
    return np.mean(prices[-n:])

def volatility(prices, n=30):
    if len(prices) < n+1:
        return 0.02
    prices_slice = prices[-n:]
    ret = np.diff(prices_slice) / prices_slice[:-1]
    return np.std(ret)

def get_position_qty(symbol):
    try:
        return int(api.get_position(symbol).qty)
    except Exception as e:
        logger.warning(f"获取 {symbol} 持仓失败: {e}")
        return 0

def get_account_info():
    acc = api.get_account()
    return {
        "cash": float(acc.cash),
        "equity": float(acc.equity),
        "last_equity": float(acc.last_equity)
    }

# ====================== 新闻获取与分析 ======================
def get_news_from_alphavantage(symbol, limit=5):
    """从Alpha Vantage获取新闻"""
    try:
        # 由于使用 dummy API 密钥，跳过 Alpha Vantage 新闻获取
        # 实际使用时请替换为有效的 API 密钥
        logger.info("跳过 Alpha Vantage 新闻获取（使用 dummy API 密钥）")
        return []
    except Exception as e:
        logger.error(f"Alpha Vantage新闻获取失败: {e}")
        return []

def get_news_from_yahoo(symbol, limit=5):
    """从Yahoo Finance获取新闻"""
    try:
        url = f"https://finance.yahoo.com/quote/{symbol}/news"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        news_items = []
        # 查找新闻标题和链接
        for item in soup.select('.js-content-viewer')[:limit]:
            title_elem = item.select_one('.Mb(5px)')
            if title_elem:
                title = title_elem.text.strip()
                url = "https://finance.yahoo.com" + title_elem.get('href', '')
                news_items.append({
                    "source": "Yahoo Finance",
                    "title": title,
                    "summary": "",
                    "url": url,
                    "timestamp": datetime.now().isoformat(),
                    "symbol": symbol
                })
        return news_items
    except Exception as e:
        logger.error(f"Yahoo Finance新闻获取失败: {e}")
        return []

def cross_validate_news(news_list):
    """交叉验证新闻信息"""
    # 按标题分组
    news_by_title = {}
    for news in news_list:
        # 标准化标题（去除标点和大小写）
        normalized_title = re.sub(r'[\s\-:]+', ' ', news['title'].lower()).strip()
        if normalized_title not in news_by_title:
            news_by_title[normalized_title] = []
        news_by_title[normalized_title].append(news)
    
    # 筛选多源验证的新闻
    validated_news = []
    for title, items in news_by_title.items():
        if len(items) >= 2:
            # 取最早的时间戳
            items.sort(key=lambda x: x['timestamp'])
            validated_item = items[0].copy()
            validated_item['sources'] = [item['source'] for item in items]
            validated_item['validation_count'] = len(items)
            validated_news.append(validated_item)
        elif len(items) == 1:
            # 单源新闻也保留，但标记为未验证
            items[0]['sources'] = [items[0]['source']]
            items[0]['validation_count'] = 1
            validated_news.append(items[0])
    
    return validated_news

def analyze_news_impact(news):
    """分析新闻对股票/基金的影响"""
    try:
        prompt = f"""
你是专业的金融分析师，请分析以下新闻对{news['symbol']}的影响：

标题：{news['title']}
摘要：{news.get('summary', '无')}
来源：{', '.join(news['sources'])}

请提供：
1. 影响方向（正面/负面/中性）
2. 影响程度（高/中/低）
3. 影响持续时间（短期/中期/长期）
4. 简要分析理由

只输出JSON格式：
{{
    "direction": "正面|负面|中性",
    "magnitude": "高|中|低",
    "duration": "短期|中期|长期",
    "reason": "分析理由"
}}
"""
        
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers, json=data, timeout=30
        )
        res = response.json()
        reply = res["choices"][0]["message"]["content"].strip()
        impact = json.loads(reply)
        return impact
    except Exception as e:
        logger.error(f"新闻影响分析失败: {e}")
        return {
            "direction": "中性",
            "magnitude": "低",
            "duration": "短期",
            "reason": "分析失败"
        }

def news_analysis():
    """新闻分析主函数"""
    all_news = []
    
    # 获取每个标的的新闻
    for symbol in SYMBOLS:
        # 从多个来源获取新闻
        av_news = get_news_from_alphavantage(symbol)
        yahoo_news = get_news_from_yahoo(symbol)
        all_news.extend(av_news)
        all_news.extend(yahoo_news)
    
    # 交叉验证
    validated_news = cross_validate_news(all_news)
    
    # 分析每条新闻的影响
    analyzed_news = []
    for news in validated_news:
        impact = analyze_news_impact(news)
        news.update(impact)
        analyzed_news.append(news)
    
    # 保存分析结果
    news_data = {
        "timestamp": datetime.now().isoformat(),
        "total_news": len(analyzed_news),
        "validated_news": len([n for n in analyzed_news if n['validation_count'] >= 2]),
        "news_items": analyzed_news
    }
    
    with open(NEWS_FILE, 'w', encoding='utf-8') as f:
        json.dump(news_data, f, indent=2, ensure_ascii=False)
    
    # 发送重要新闻通知
    important_news = [n for n in analyzed_news if n['magnitude'] == '高' or n['validation_count'] >= 2]
    if important_news:
        content = "\n".join([f"📰 {n['title']}\n影响: {n['direction']}/{n['magnitude']}\n来源: {', '.join(n['sources'])}" for n in important_news[:5]])
        wechat_push("📊 重要市场新闻分析", content)
    
    logger.info(f"新闻分析完成，共处理 {len(analyzed_news)} 条新闻")
    return analyzed_news

# ====================== 估值分位 ======================
def pe_percentile(prices):
    if len(prices) < 120:
        return 50
    current = prices[-1]
    p20 = np.percentile(prices, 20)
    p80 = np.percentile(prices, 80)
    if current < p20:
        return 15
    elif current > p80:
        return 85
    else:
        return 50

# ====================== 进化参数 ======================
def load_evo_params():
    default = {
        "ma_fast": 20,
        "ma_slow": 60,
        "buy_drawdown": 0.05,
        "sell_drawdown": 0.10,
        "vol_threshold": 0.02,
        "version": 1
    }
    if os.path.exists(EVOLUTION_FILE):
        with open(EVOLUTION_FILE, 'r', encoding='utf-8') as f:
            return {**default, **json.load(f)}
    return default

def save_evo_params(params):
    with open(EVOLUTION_FILE, 'w', encoding='utf-8') as f:
        json.dump(params, f, indent=2, ensure_ascii=False)

# ====================== 交易日志 ======================
def log_trade(symbol, signal, price, reason):
    log = {
        "time": datetime.now().isoformat(),
        "symbol": symbol,
        "signal": signal,
        "price": round(price, 2),
        "reason": reason
    }
    logs = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            try:
                logs = json.load(f)
            except (json.JSONDecodeError, IOError):
                logs = []
    logs.append(log)
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump(logs, f, indent=2, ensure_ascii=False)

# ====================== 微信推送 ======================
def wechat_push(title, content):
    if not SCKEY:
        return
    url = f"https://sctapi.ftqq.com/{SCKEY}.send"
    data = {"title": title, "desp": content}
    try:
        requests.post(url, data=data, timeout=10)
    except requests.RequestException:
        logger.error("微信推送失败")

# ====================== AI 决策 ======================
def get_news_impact(symbol):
    """获取新闻对特定标的的影响"""
    if not os.path.exists(NEWS_FILE):
        return 0
    
    try:
        with open(NEWS_FILE, 'r', encoding='utf-8') as f:
            news_data = json.load(f)
        
        # 筛选该标的的新闻
        symbol_news = [n for n in news_data.get('news_items', []) if n['symbol'] == symbol]
        
        # 计算综合影响分数
        impact_score = 0
        for news in symbol_news:
            # 影响方向评分
            direction_score = 1 if news['direction'] == '正面' else -1 if news['direction'] == '负面' else 0
            # 影响程度权重
            magnitude_weight = 3 if news['magnitude'] == '高' else 2 if news['magnitude'] == '中' else 1
            # 验证权重
            validation_weight = news['validation_count']
            # 时间衰减（最近24小时权重最高）
            news_time = datetime.fromisoformat(news['timestamp'])
            hours_since = (datetime.now() - news_time).total_seconds() / 3600
            time_weight = max(0, 1 - hours_since / 24)
            
            # 计算单条新闻的影响分数
            news_score = direction_score * magnitude_weight * validation_weight * time_weight
            impact_score += news_score
        
        return impact_score
    except Exception as e:
        logger.error(f"获取新闻影响失败: {e}")
        return 0

def get_fund_news_impact(symbol):
    """获取基金消息情报对特定标的的影响"""
    try:
        # 读取基金消息情报分析结果
        if os.path.exists("fund_news_intelligence.json"):
            with open("fund_news_intelligence.json", "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # 筛选与该标的相关的消息
            symbol_news = []
            for news in data.get("results", []):
                # 检查代码是否匹配
                if news["code"] == symbol or symbol in news["code"]:
                    symbol_news.append(news)
            
            # 计算综合影响分数
            if symbol_news:
                total_score = 0
                for news in symbol_news:
                    # 规则分数
                    rule_score = news["score"]
                    # 大模型分数
                    llm_score = 0
                    if news.get("llm_sentiment") == "看多":
                        llm_score = 2 if news.get("llm_level") == "重大" else 1
                    elif news.get("llm_sentiment") == "看空":
                        llm_score = -2 if news.get("llm_level") == "重大" else -1
                    # 综合分数（规则分数占60%，大模型分数占40%）
                    combined_score = rule_score * 0.6 + llm_score * 0.4
                    total_score += combined_score
                
                avg_score = total_score / len(symbol_news)
                return avg_score * 2  # 放大影响
        return 0
    except Exception as e:
        logger.error(f"获取基金消息情报影响失败: {e}")
        return 0

def ai_decision(symbol):
    params = load_evo_params()
    closes = get_closes(symbol, 120)
    if len(closes) < 60:
        return "HOLD", "数据不足"

    maf = ma(closes, params["ma_fast"])
    mas = ma(closes, params["ma_slow"])
    vol = volatility(closes, 30)
    current = closes[-1]

    uptrend = maf > mas
    high20 = np.max(closes[-20:])
    dd = (high20 - current) / high20
    pe = pe_percentile(closes)
    
    # 获取新闻影响
    news_impact = get_news_impact(symbol)
    # 获取基金消息情报影响
    fund_news_impact = get_fund_news_impact(symbol)
    # 综合影响分数
    total_impact = news_impact + fund_news_impact

    # 基础决策逻辑
    if uptrend and dd > params["buy_drawdown"] and pe < 50:
        # 新闻和基金消息情报正面影响增强买入信号
        if total_impact > 0:
            return "BUY", f"趋势向上+回调{dd:.1%}+估值{pe}%+综合正面影响"
        else:
            return "BUY", f"趋势向上+回调{dd:.1%}+估值{pe}%"
    elif not uptrend and dd > params["sell_drawdown"] and pe > 60:
        # 新闻和基金消息情报负面影响增强卖出信号
        if total_impact < 0:
            return "SELL", f"趋势向下+回撤{dd:.1%}+估值偏高+综合负面影响"
        else:
            return "SELL", f"趋势向下+回撤{dd:.1%}+估值偏高"
    else:
        # 综合影响可能改变持仓决策
        if total_impact > 5:  # 强正面影响
            return "BUY", f"综合强正面影响+趋势{uptrend} 波动率{vol:.2%}"
        elif total_impact < -5:  # 强负面影响
            return "SELL", f"综合强负面影响+趋势{uptrend} 波动率{vol:.2%}"
        else:
            return "HOLD", f"趋势{uptrend} 波动率{vol:.2%} 综合影响{total_impact:.1f}"

# ====================== 风控 ======================
def daily_risk():
    global STOP_TRADING
    acc = get_account_info()
    if acc["last_equity"] <= 0:
        return False
    loss = (acc["last_equity"] - acc["equity"]) / acc["last_equity"]
    if loss >= MAX_DAILY_LOSS:
        STOP_TRADING = True
        wechat_push("⚠️AI交易预警", "单日亏损超限，已暂停交易")
    return STOP_TRADING

# ====================== 趋势分析 ======================
def analyze_trend():
    """分析当前市场趋势"""
    trend_data = {}
    
    for symbol in SYMBOLS:
        closes = get_closes(symbol, 180)  # 获取180天数据，增加数据量以提高分析准确性
        if len(closes) < 60:
            trend_data[symbol] = "数据不足"
            continue
        
        # 计算趋势指标
        # 1. 移动平均线
        ma20 = ma(closes, 20)
        ma60 = ma(closes, 60)
        ma120 = ma(closes, 120)
        
        # 2. 趋势强度判断
        trend_strength = 0
        if ma20 > ma60 and ma60 > ma120:
            trend = "强劲上涨趋势"
            trend_strength = 3
        elif ma20 > ma60:
            trend = "上涨趋势"
            trend_strength = 2
        elif ma20 > ma60 and closes[-1] > ma20:
            trend = "温和上涨趋势"
            trend_strength = 1
        elif ma20 < ma60 and ma60 < ma120:
            trend = "强劲下跌趋势"
            trend_strength = -3
        elif ma20 < ma60:
            trend = "下跌趋势"
            trend_strength = -2
        elif ma20 < ma60 and closes[-1] < ma20:
            trend = "温和下跌趋势"
            trend_strength = -1
        else:
            # 横盘震荡的细分
            volatility = volatility(closes, 30)
            if volatility < 0.015:
                trend = "低波动横盘"
            elif volatility > 0.03:
                trend = "高波动横盘"
            else:
                trend = "横盘震荡"
            trend_strength = 0
        
        # 3. 波动率
        vol = volatility(closes, 30)
        
        # 4. 最近表现
        recent_return = (closes[-1] - closes[-20]) / closes[-20] * 100
        medium_return = (closes[-1] - closes[-60]) / closes[-60] * 100
        long_return = (closes[-1] - closes[-120]) / closes[-120] * 100
        
        # 5. 成交量分析（如果有数据）
        volume_trend = "稳定"
        
        # 6. 技术指标
        rsi = calculate_rsi(closes, 14) if len(closes) >= 14 else 50
        macd = calculate_macd(closes) if len(closes) >= 26 else 0
        
        trend_data[symbol] = {
            "trend": trend,
            "trend_strength": trend_strength,
            "volatility": vol,
            "recent_return": recent_return,
            "medium_return": medium_return,
            "long_return": long_return,
            "ma20": ma20,
            "ma60": ma60,
            "ma120": ma120,
            "rsi": rsi,
            "macd": macd,
            "volume_trend": volume_trend
        }
    
    # 计算整体市场趋势
    if trend_data:
        valid_trends = [v for v in trend_data.values() if isinstance(v, dict)]
        if valid_trends:
            avg_strength = sum(item['trend_strength'] for item in valid_trends) / len(valid_trends)
            avg_volatility = sum(item['volatility'] for item in valid_trends) / len(valid_trends)
            avg_return = sum(item['recent_return'] for item in valid_trends) / len(valid_trends)
            
            # 整体市场趋势判断
            if avg_strength > 1.5:
                market_trend = "强劲牛市"
            elif avg_strength > 0:
                market_trend = "温和牛市"
            elif avg_strength < -1.5:
                market_trend = "强劲熊市"
            elif avg_strength < 0:
                market_trend = "温和熊市"
            else:
                market_trend = "震荡市"
            
            trend_data["MARKET"] = {
                "trend": market_trend,
                "avg_strength": avg_strength,
                "avg_volatility": avg_volatility,
                "avg_return": avg_return,
                "components": len(valid_trends)
            }
    
    return trend_data

def calculate_rsi(prices, period=14):
    """计算RSI指标"""
    deltas = np.diff(prices)
    gain = deltas[deltas > 0].sum() / period
    loss = -deltas[deltas < 0].sum() / period
    rs = gain / loss if loss != 0 else 100
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_macd(prices, fast_period=12, slow_period=26, signal_period=9):
    """计算MACD指标"""
    fast_ema = np.mean(prices[-fast_period:])
    slow_ema = np.mean(prices[-slow_period:])
    macd_line = fast_ema - slow_ema
    return macd_line


# ====================== GPT 自动进化 ======================
def gpt_auto_evolve():
    try:
        params = load_evo_params()
        
        # 加载交易日志
        log_content = ""
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'r', encoding='utf-8') as f:
                log_content = f.read()
        else:
            log_content = "{\"logs\": []}"
        
        # 分析当前趋势
        trend_data = analyze_trend()
        
        # 分析历史性能
        performance_analysis = analyze_performance()
        
        # 构建进化提示
        prompt = f"""
        你是专业量化策略优化AI，精通趋势跟随和风险管理。
        
        当前参数：{json.dumps(params, indent=2, ensure_ascii=False)}
        交易日志：{log_content}
        当前市场趋势：{json.dumps(trend_data, indent=2, ensure_ascii=False)}
        历史性能分析：{json.dumps(performance_analysis, indent=2, ensure_ascii=False)}
        
        请根据以下要求优化策略参数：
        1. 分析当前市场趋势的强度和持续性
        2. 评估历史交易性能，识别策略的优势和劣势
        3. 针对不同的市场趋势状态，调整适合的参数：
           - 强劲牛市：优化买入时机，调整止盈策略
           - 温和牛市：平衡风险和收益
           - 震荡市：减少交易频率，提高信号阈值
           - 温和熊市：增加止损保护
           - 强劲熊市：保守策略，降低仓位
        4. 考虑技术指标（RSI、MACD）对策略的影响
        5. 优化参数以适应当前波动率水平
        6. 给出具体的参数调整建议和详细的优化理由
        
        只输出JSON，不要多余文字：
        {{
            "ma_fast": 整数,
            "ma_slow": 整数,
            "buy_drawdown": 0.0x,
            "sell_drawdown": 0.0x,
            "vol_threshold": 0.0xx,
            "reason": "优化说明",
            "market_adaptation": "适应市场状态的说明"
        }}
        """
        
        # 尝试使用本地大模型进行进化
        try:
            # 使用本地LM Studio大模型
            llm_client = OpenAI(
                api_key="dummy-key",
                base_url="http://localhost:1234/v1"
            )
            response = llm_client.chat.completions.create(
                model="local-model",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2
            )
            reply = response.choices[0].message.content.strip()
            new_params = json.loads(reply)
        except Exception as local_error:
            logger.warning(f"本地大模型进化失败，尝试使用OpenAI API: {local_error}")
            # 回退到OpenAI API
            try:
                headers = {
                    "Authorization": f"Bearer {OPENAI_API_KEY}",
                    "Content-Type": "application/json"
                }
                data = {
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2
                }
                response = requests.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers=headers, json=data, timeout=60
                )
                res = response.json()
                reply = res["choices"][0]["message"]["content"].strip()
                new_params = json.loads(reply)
            except Exception as openai_error:
                logger.error(f"OpenAI API进化失败: {openai_error}")
                # 使用默认进化逻辑
                new_params = generate_default_evolution(params, trend_data)

        old_ver = params["version"]
        params.update(new_params)
        params["version"] = old_ver + 1
        save_evo_params(params)

        msg = f"✅ AI 自动进化 v{params['version']}\n原因：{new_params.get('reason', '默认进化')}\n市场适应：{new_params.get('market_adaptation', '通用策略')}"
        wechat_push("🧠 AI 进化成功", msg)
        logger.error(msg)
    except Exception as e:
        logger.error(f"进化失败: {e}")
        wechat_push("❌ AI 进化失败", f"错误: {e}")

def analyze_performance():
    """分析历史交易性能"""
    try:
        if not os.path.exists(LOG_FILE):
            return {
                "total_trades": 0,
                "win_rate": 0,
                "average_return": 0,
                "max_win": 0,
                "max_loss": 0
            }
        
        with open(LOG_FILE, 'r', encoding='utf-8') as f:
            logs = json.load(f)
        
        if not logs:
            return {
                "total_trades": 0,
                "win_rate": 0,
                "average_return": 0,
                "max_win": 0,
                "max_loss": 0
            }
        
        # 分析交易性能
        total_trades = len(logs)
        buy_prices = {}
        sell_prices = {}
        returns = []
        
        for log in logs:
            symbol = log['symbol']
            signal = log['signal']
            price = log['price']
            
            if signal == 'BUY':
                buy_prices[symbol] = price
            elif signal == 'SELL' and symbol in buy_prices:
                buy_price = buy_prices[symbol]
                return_pct = (price - buy_price) / buy_price * 100
                returns.append(return_pct)
                del buy_prices[symbol]
        
        if returns:
            win_trades = len([r for r in returns if r > 0])
            win_rate = win_trades / len(returns) * 100
            average_return = sum(returns) / len(returns)
            max_win = max(returns) if returns else 0
            max_loss = min(returns) if returns else 0
        else:
            win_rate = 0
            average_return = 0
            max_win = 0
            max_loss = 0
        
        return {
            "total_trades": total_trades,
            "win_rate": win_rate,
            "average_return": average_return,
            "max_win": max_win,
            "max_loss": max_loss,
            "sample_size": len(returns)
        }
    except Exception as e:
        logger.error(f"性能分析失败: {e}")
        return {
            "total_trades": 0,
            "win_rate": 0,
            "average_return": 0,
            "max_win": 0,
            "max_loss": 0
        }

def generate_default_evolution(params, trend_data):
    """默认进化逻辑，当LLM调用失败时使用"""
    new_params = params.copy()
    
    # 分析市场趋势
    market_trend = "震荡市"
    avg_strength = 0
    
    if "MARKET" in trend_data and isinstance(trend_data["MARKET"], dict):
        market_trend = trend_data["MARKET"].get("trend", "震荡市")
        avg_strength = trend_data["MARKET"].get("avg_strength", 0)
    
    # 根据市场趋势调整参数
    if "强劲牛市" in market_trend:
        # 牛市策略：更积极的买入，更高的止盈
        new_params["ma_fast"] = 15
        new_params["ma_slow"] = 50
        new_params["buy_drawdown"] = 0.03  # 更小的回调就买入
        new_params["sell_drawdown"] = 0.12  # 更大的回撤才卖出
        new_params["vol_threshold"] = 0.025
        reason = "强劲牛市环境，采用更积极的趋势跟随策略"
        market_adaptation = "适应强劲牛市，提高买入频率，扩大止盈空间"
    elif "温和牛市" in market_trend:
        # 温和牛市：平衡策略
        new_params["ma_fast"] = 20
        new_params["ma_slow"] = 60
        new_params["buy_drawdown"] = 0.05
        new_params["sell_drawdown"] = 0.10
        new_params["vol_threshold"] = 0.02
        reason = "温和牛市环境，采用平衡的趋势跟随策略"
        market_adaptation = "适应温和牛市，保持合理的风险收益比"
    elif "震荡市" in market_trend:
        # 震荡市：保守策略
        new_params["ma_fast"] = 25
        new_params["ma_slow"] = 70
        new_params["buy_drawdown"] = 0.07  # 更大的回调才买入
        new_params["sell_drawdown"] = 0.08  # 更小的回撤就卖出
        new_params["vol_threshold"] = 0.015
        reason = "震荡市环境，采用保守的趋势跟随策略"
        market_adaptation = "适应震荡市，减少交易频率，提高信号阈值"
    elif "温和熊市" in market_trend:
        # 温和熊市：防御策略
        new_params["ma_fast"] = 18
        new_params["ma_slow"] = 65
        new_params["buy_drawdown"] = 0.08  # 更大的回调才买入
        new_params["sell_drawdown"] = 0.06  # 更小的回撤就卖出
        new_params["vol_threshold"] = 0.02
        reason = "温和熊市环境，采用防御性策略"
        market_adaptation = "适应温和熊市，增加止损保护，降低仓位"
    elif "强劲熊市" in market_trend:
        # 强劲熊市：极度保守策略
        new_params["ma_fast"] = 15
        new_params["ma_slow"] = 75
        new_params["buy_drawdown"] = 0.10  # 非常大的回调才买入
        new_params["sell_drawdown"] = 0.04  # 很小的回撤就卖出
        new_params["vol_threshold"] = 0.01
        reason = "强劲熊市环境，采用极度保守策略"
        market_adaptation = "适应强劲熊市，避免抄底，专注风险控制"
    else:
        # 默认策略
        reason = "市场趋势不明确，采用中性策略"
        market_adaptation = "适应未知市场环境，保持平衡策略"
    
    return {
        "ma_fast": new_params["ma_fast"],
        "ma_slow": new_params["ma_slow"],
        "buy_drawdown": new_params["buy_drawdown"],
        "sell_drawdown": new_params["sell_drawdown"],
        "vol_threshold": new_params["vol_threshold"],
        "reason": reason,
        "market_adaptation": market_adaptation
    }

# ====================== 交易执行 ======================
def execute_trade():
    if daily_risk():
        return
    
    for symbol in SYMBOLS:
        signal, reason = ai_decision(symbol)
        current_price = get_closes(symbol, 1)[-1] if len(get_closes(symbol, 1)) > 0 else 0
        
        # 国内版：只提供决策建议
        if VERSION == "domestic":
            if signal in ["BUY", "SELL"]:
                # 记录决策建议
                log_trade(symbol, signal, current_price, reason)
                # 推送决策建议
                action = "买入" if signal == "BUY" else "卖出"
                wechat_push(f"📊 [决策建议] {action} {symbol}", f"价格: ${current_price}\n原因: {reason}\n⚠️ 国内版：只提供决策建议，不执行自动交易")
                logger.info(f"[决策建议] {action} {symbol}，价格: ${current_price}，原因: {reason}")
        # 国外版：支持自动交易
        else:
            if signal == "BUY" and get_position_qty(symbol) == 0:
                if TEST_MODE:
                    # 测试模式：只记录和推送，不执行交易
                    log_trade(symbol, "BUY", current_price, reason)
                    wechat_push(f"📈 [测试模式] 买入 {symbol}", f"价格: ${current_price}\n原因: {reason}\n⚠️ 测试模式：未执行实际交易")
                    logger.info(f"[测试模式] 模拟买入 {symbol}，价格: ${current_price}")
                else:
                    # 正常模式：执行实际交易
                    try:
                        api.submit_order(
                            symbol=symbol,
                            qty=POSITION_SIZE,
                            side='buy',
                            type='market',
                            time_in_force='gtc'
                        )
                        log_trade(symbol, "BUY", current_price, reason)
                        wechat_push(f"📈 买入 {symbol}", f"价格: ${current_price}\n原因: {reason}")
                    except Exception as e:
                        logger.error(f"买入失败 {symbol}: {e}")
            
            elif signal == "SELL" and get_position_qty(symbol) > 0:
                if TEST_MODE:
                    # 测试模式：只记录和推送，不执行交易
                    log_trade(symbol, "SELL", current_price, reason)
                    wechat_push(f"📉 [测试模式] 卖出 {symbol}", f"价格: ${current_price}\n原因: {reason}\n⚠️ 测试模式：未执行实际交易")
                    logger.info(f"[测试模式] 模拟卖出 {symbol}，价格: ${current_price}")
                else:
                    # 正常模式：执行实际交易
                    try:
                        api.submit_order(
                            symbol=symbol,
                            qty=get_position_qty(symbol),
                            side='sell',
                            type='market',
                            time_in_force='gtc'
                        )
                        log_trade(symbol, "SELL", current_price, reason)
                        wechat_push(f"📉 卖出 {symbol}", f"价格: ${current_price}\n原因: {reason}")
                    except Exception as e:
                        logger.error(f"卖出失败 {symbol}: {e}")

# ====================== 定时任务 ======================
schedule.every(1).hour.do(execute_trade)
schedule.every(2).hours.do(news_analysis)  # 每2小时分析一次新闻
schedule.every(5).minutes.do(trading_agent.run_cycle)  # 每5分钟执行一次AI基金智能体全流程
schedule.every().day.at("23:59").do(gpt_auto_evolve)

# ====================== 主循环 ======================
def main():
    logger.info("AI 基金智能体启动中...")
    
    # 显示版本信息
    version_name = "国内版（只提供决策建议）" if VERSION == "domestic" else "国外版（支持自动交易）"
    logger.info(f"当前版本: {version_name}")
    
    # 显示风险提示
    logger.info("=" * 70)
    logger.warning("⚠️  风险提示（必须遵守）")
    logger.info("=" * 70)
    logger.info("1. 本方案不构成投资建议，仅为信息分析工具")
    logger.info("2. 交叉验证不能 100% 避免假消息，需结合基本面与技术面综合判断")
    logger.info("3. 量化模型需回测验证，实盘轻仓测试")
    logger.info("=" * 70 + "\n")
    
    wechat_push(f"🚀 AI 基金智能体已启动 ({version_name})", "24小时运行中")
    
    # 启动时执行一次新闻分析
    logger.info("执行初始新闻分析...")
    news_analysis()
    
    # 启动时执行一次AI基金智能体全流程
    logger.info("执行初始AI基金智能体全流程...")
    trading_agent.run_cycle()
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    main()