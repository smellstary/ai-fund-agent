import streamlit as st
import pandas as pd
import numpy as np
import json
import os
import time
from datetime import datetime
import subprocess
import threading

# ====================== 页面配置 ======================
st.set_page_config(
    page_title="AI基金智能体",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ====================== 风险提示 ======================
def show_risk_warning():
    st.warning("""
    **风险提示（必须遵守）**
    1. 本方案不构成投资建议，仅为信息分析工具
    2. 交叉验证不能 100% 避免假消息，需结合基本面与技术面综合判断
    3. 量化模型需回测验证，实盘轻仓测试
    """)

# ====================== 系统控制 ======================
core_process = None


def start_core_system(version="domestic"):
    """启动核心系统"""
    global core_process
    if core_process is None or core_process.poll() is not None:
        # 启动核心系统，传递版本参数
        core_process = subprocess.Popen(
            ["python", "-c", f"import os; os.environ['VERSION']='{version}'; exec(open('ai_fund_agent.py').read())"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return True
    return False


def stop_core_system():
    """停止核心系统"""
    global core_process
    if core_process is not None and core_process.poll() is None:
        core_process.terminate()
        core_process.wait(timeout=5)
        core_process = None
        return True
    return False


def is_core_running():
    """检查核心系统是否运行"""
    global core_process
    return core_process is not None and core_process.poll() is None


# ====================== 加载数据 ======================
def load_trade_log():
    """加载交易日志"""
    if os.path.exists("trade_log.json"):
        try:
            with open("trade_log.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def load_news_analysis():
    """加载新闻分析结果"""
    if os.path.exists("news_analysis.json"):
        try:
            with open("news_analysis.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {"news_items": []}
    return {"news_items": []}

def load_fund_news_intelligence():
    """加载基金消息情报分析结果"""
    if os.path.exists("fund_news_intelligence.json"):
        try:
            with open("fund_news_intelligence.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {"results": []}
    return {"results": []}

def load_risk_management():
    """加载风险控制数据"""
    if os.path.exists("risk_management.json"):
        try:
            with open("risk_management.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {"positions": {}, "cost_prices": {}}
    return {"positions": {}, "cost_prices": {}}

# ====================== 主页面 ======================
def main():
    # 标题
    st.title("🤖 AI基金智能体")
    st.subheader("24小时运行 + 自动进化 + 自动交易 + 微信推送")
    
    # 风险提示
    show_risk_warning()
    
    # 侧边栏
    with st.sidebar:
        st.header("系统配置")
        
        # 版本选择
        st.subheader("版本选择")
        version = st.selectbox(
            "选择版本",
            options=["domestic", "foreign"],
            format_func=lambda x: "国内版（只提供决策建议）" if x == "domestic" else "国外版（支持自动交易）",
            index=0
        )
        
        # 运行模式
        test_mode = st.checkbox("测试模式", value=True, help="测试模式：只推送信息，不交易")
        
        # 监控标的
        st.subheader("监控标的")
        funds = st.text_input("基金代码", value="000001,161725,007119")
        stocks = st.text_input("股票代码", value="000001,600036,000858")
        
        # 风险控制参数
        st.subheader("风险控制参数")
        total_asset = st.number_input("总资金", value=10000.0, min_value=1000.0)
        max_single_pos_ratio = st.slider("单标的最大仓位比例", 0.05, 0.5, 0.2, 0.05)
        stop_loss_pct = st.slider("止损比例", 0.01, 0.2, 0.05, 0.01)
        take_profit_pct = st.slider("止盈比例", 0.05, 0.3, 0.12, 0.01)
        
        # 运行控制
        st.subheader("系统控制")
        
        if st.button("启动核心系统"):
            if start_core_system(version):
                st.success(f"核心系统已启动！（{version}版本）")
            else:
                st.warning("核心系统已经在运行中！")
        
        if st.button("停止核心系统"):
            if stop_core_system():
                st.success("核心系统已停止！")
            else:
                st.warning("核心系统未运行！")
        
        # 显示核心系统状态
        if is_core_running():
            st.success("核心系统状态: 运行中")
        else:
            st.info("核心系统状态: 已停止")
    
    # 主内容区
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["仪表盘", "新闻分析", "交易记录", "风险控制", "系统日志"])
    
    # 仪表盘
    with tab1:
        st.header("系统状态")
        
        # 系统状态卡片
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总资金", f"¥{total_asset:,.2f}")
        
        with col2:
            st.metric("运行状态", "运行中" if is_core_running() else "已停止")
        
        with col3:
            st.metric("最新分析时间", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        
        with col4:
            st.metric("监控标的数", len(funds.split(",")) + len(stocks.split(",")))
        
        # 持仓概览
        st.subheader("持仓概览")
        risk_data = load_risk_management()
        positions = risk_data.get("positions", {})
        
        if positions:
            pos_df = pd.DataFrame.from_dict(positions, orient="index", columns=["持仓金额"])
            pos_df.index.name = "标的"
            st.dataframe(pos_df)
            
            # 持仓饼图
            st.subheader("持仓分布")
            st.pyplot()  # 这里可以添加饼图
        else:
            st.info("暂无持仓数据")
    
    # 新闻分析
    with tab2:
        st.header("新闻分析")
        
        # 基金消息情报
        st.subheader("基金消息情报")
        fund_news_data = load_fund_news_intelligence()
        fund_news = fund_news_data.get("results", [])
        
        if fund_news:
            fund_news_df = pd.DataFrame(fund_news)
            st.dataframe(fund_news_df[['code', 'title', 'time', 'source', 'llm_sentiment', 'llm_level', 'llm_suggestion']])
        else:
            st.info("暂无基金消息情报数据")
        
        # 市场新闻
        st.subheader("市场新闻")
        news_data = load_news_analysis()
        market_news = news_data.get("news_items", [])
        
        if market_news:
            market_news_df = pd.DataFrame(market_news)
            st.dataframe(market_news_df[['symbol', 'title', 'timestamp', 'sources', 'direction', 'magnitude']])
        else:
            st.info("暂无市场新闻数据")
    
    # 交易记录
    with tab3:
        st.header("交易记录")
        
        trade_logs = load_trade_log()
        
        if trade_logs:
            trade_df = pd.DataFrame(trade_logs)
            trade_df['time'] = pd.to_datetime(trade_df['time'])
            trade_df = trade_df.sort_values('time', ascending=False)
            
            st.dataframe(trade_df)
            
            # 交易统计
            st.subheader("交易统计")
            buy_count = len(trade_df[trade_df['signal'] == 'BUY'])
            sell_count = len(trade_df[trade_df['signal'] == 'SELL'])
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("买入次数", buy_count)
            with col2:
                st.metric("卖出次数", sell_count)
        else:
            st.info("暂无交易记录")
    
    # 风险控制
    with tab4:
        st.header("风险控制")
        
        # 风险参数
        st.subheader("风险参数设置")
        risk_params = {
            "总资金": f"¥{total_asset:,.2f}",
            "单标的最大仓位": f"{max_single_pos_ratio*100:.1f}%",
            "止损比例": f"{stop_loss_pct*100:.1f}%",
            "止盈比例": f"{take_profit_pct*100:.1f}%"
        }
        
        for key, value in risk_params.items():
            st.write(f"**{key}**: {value}")
        
        # 风险状态
        st.subheader("风险状态")
        risk_data = load_risk_management()
        positions = risk_data.get("positions", {})
        cost_prices = risk_data.get("cost_prices", {})
        
        if positions:
            risk_status = []
            for code, amount in positions.items():
                cost = cost_prices.get(code, 0)
                # 这里可以添加当前价格和风险计算
                risk_status.append({
                    "标的": code,
                    "持仓金额": amount,
                    "成本价": cost,
                    "风险状态": "正常"
                })
            
            risk_df = pd.DataFrame(risk_status)
            st.dataframe(risk_df)
        else:
            st.info("暂无风险数据")
    
    # 系统日志
    with tab5:
        st.header("系统日志")
        
        # 模拟日志
        logs = [
            {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": "INFO", "message": "系统启动成功"},
            {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": "INFO", "message": "执行初始新闻分析"},
            {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": "INFO", "message": "执行初始AI基金智能体全流程"},
            {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": "INFO", "message": "暂无新消息，系统正常运行"}
        ]
        
        log_df = pd.DataFrame(logs)
        st.dataframe(log_df)
    
    # 主内容区
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["仪表盘", "新闻分析", "交易记录", "风险控制", "系统日志", "趋势分析与进化"])
    
    # 趋势分析与自我进化
    with tab6:
        st.header("趋势分析与自我进化")
        
        # 趋势分析
        st.subheader("市场趋势分析")
        
        # 加载实际趋势数据
        def load_trend_data():
            """加载趋势分析数据"""
            try:
                # 执行趋势分析
                import subprocess
                result = subprocess.run(
                    ["python", "-c", "import json; from ai_fund_agent import analyze_trend; print(json.dumps(analyze_trend()))"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0:
                    return json.loads(result.stdout)
                else:
                    return {}
            except Exception as e:
                print(f"加载趋势数据失败: {e}")
                return {}
        
        trend_data = load_trend_data()
        
        if trend_data:
            # 显示市场整体趋势
            if "MARKET" in trend_data:
                market_trend = trend_data["MARKET"]
                st.subheader("整体市场趋势")
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("市场趋势", market_trend.get("trend", "未知"))
                with col2:
                    st.metric("趋势强度", f"{market_trend.get('avg_strength', 0):.2f}")
                with col3:
                    st.metric("平均波动率", f"{market_trend.get('avg_volatility', 0)*100:.2f}%")
                with col4:
                    st.metric("平均收益", f"{market_trend.get('avg_return', 0):.2f}%")
            
            # 显示各标的趋势
            st.subheader("各标的趋势分析")
            symbol_trends = {k: v for k, v in trend_data.items() if k != "MARKET" and isinstance(v, dict)}
            
            if symbol_trends:
                trend_df = pd.DataFrame.from_dict(symbol_trends, orient="index")
                # 格式化数据
                if "volatility" in trend_df.columns:
                    trend_df["volatility"] = (trend_df["volatility"] * 100).round(2)
                if "recent_return" in trend_df.columns:
                    trend_df["recent_return"] = trend_df["recent_return"].round(2)
                if "medium_return" in trend_df.columns:
                    trend_df["medium_return"] = trend_df["medium_return"].round(2)
                if "long_return" in trend_df.columns:
                    trend_df["long_return"] = trend_df["long_return"].round(2)
                if "rsi" in trend_df.columns:
                    trend_df["rsi"] = trend_df["rsi"].round(2)
                if "macd" in trend_df.columns:
                    trend_df["macd"] = trend_df["macd"].round(4)
                
                st.dataframe(trend_df)
            else:
                st.info("暂无标的趋势数据")
        else:
            st.info("暂无趋势分析数据")
        
        # 自我进化
        st.subheader("自我进化")
        
        # 进化参数
        if os.path.exists("ai_evolution.json"):
            try:
                with open("ai_evolution.json", "r", encoding="utf-8") as f:
                    evo_params = json.load(f)
                st.write("当前进化参数：")
                st.json(evo_params)
            except:
                st.info("暂无进化参数数据")
        else:
            st.info("暂无进化参数数据")
        
        # 性能分析
        st.subheader("策略性能分析")
        def load_performance_data():
            """加载性能分析数据"""
            try:
                import subprocess
                result = subprocess.run(
                    ["python", "-c", "import json; from ai_fund_agent import analyze_performance; print(json.dumps(analyze_performance()))"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0:
                    return json.loads(result.stdout)
                else:
                    return {}
            except Exception as e:
                print(f"加载性能数据失败: {e}")
                return {}
        
        performance_data = load_performance_data()
        if performance_data:
            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric("总交易次数", performance_data.get("total_trades", 0))
            with col2:
                st.metric("胜率", f"{performance_data.get('win_rate', 0):.1f}%")
            with col3:
                st.metric("平均收益", f"{performance_data.get('average_return', 0):.2f}%")
            with col4:
                st.metric("最大盈利", f"{performance_data.get('max_win', 0):.2f}%")
            with col5:
                st.metric("最大亏损", f"{performance_data.get('max_loss', 0):.2f}%")
        else:
            st.info("暂无性能分析数据")
        
        # 手动触发进化
        if st.button("手动触发自我进化"):
            st.success("自我进化已触发，正在分析趋势并优化参数...")
            try:
                import subprocess
                result = subprocess.run(
                    ["python", "-c", "from ai_fund_agent import gpt_auto_evolve; gpt_auto_evolve()"],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                if result.returncode == 0:
                    st.success("自我进化完成！")
                else:
                    st.error(f"进化失败: {result.stderr}")
            except Exception as e:
                st.error(f"触发进化失败: {e}")

if __name__ == "__main__":
    main()
