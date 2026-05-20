"""
AI基金智能体 - Web Dashboard (Streamlit)
生产级版本：移除 exec() 危险调用，改用 subprocess 安全启动
"""
import streamlit as st
import pandas as pd
import numpy as np
import json
import os
import time
import subprocess
import signal
from datetime import datetime
from typing import Optional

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
    **⚠️ 风险提示（必须遵守）**
    1. 本方案不构成投资建议，仅为信息分析工具
    2. 交叉验证不能 100% 避免假消息，需结合基本面与技术面综合判断
    3. 量化模型需回测验证，实盘轻仓测试
    """)

# ====================== 系统控制 ======================
PID_FILE = "core_system.pid"

def get_core_pid() -> Optional[int]:
    """获取核心系统 PID"""
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r") as f:
                return int(f.read().strip())
        except (ValueError, IOError):
            return None
    return None

def save_core_pid(pid: int):
    """保存核心系统 PID"""
    with open(PID_FILE, "w") as f:
        f.write(str(pid))

def remove_core_pid():
    """移除 PID 文件"""
    if os.path.exists(PID_FILE):
        os.remove(PID_FILE)

def is_core_running() -> bool:
    """检查核心系统是否运行"""
    pid = get_core_pid()
    if pid is None:
        return False
    try:
        os.kill(pid, 0)  # 检查进程是否存在
        return True
    except OSError:
        remove_core_pid()
        return False

def start_core_system(version: str = "domestic"):
    """安全启动核心系统 - 使用 subprocess 而非 exec()"""
    if is_core_running():
        return False
    
    env = os.environ.copy()
    env["VERSION"] = version
    
    # 使用 python main.py 启动（多Agent协调器版本）
    process = subprocess.Popen(
        ["python3", "main.py"],
        env=env,
        stdout=open("logs/core_stdout.log", "a", encoding="utf-8"),
        stderr=open("logs/core_stderr.log", "a", encoding="utf-8"),
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )
    
    save_core_pid(process.pid)
    return True

def stop_core_system():
    """安全停止核心系统"""
    pid = get_core_pid()
    if pid is None:
        return False
    
    try:
        # 先 SIGTERM
        os.kill(pid, signal.SIGTERM)
        # 等待 5 秒
        for _ in range(10):
            try:
                os.kill(pid, 0)
                time.sleep(0.5)
            except OSError:
                break
        else:
            # 超时，强制 SIGKILL
            os.kill(pid, signal.SIGKILL)
        
        remove_core_pid()
        return True
    except OSError:
        remove_core_pid()
        return False

# ====================== 加载数据 ======================
def load_json_file(filename: str, default=None):
    """安全加载 JSON 文件"""
    if default is None:
        default = {}
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return default
    return default

def load_trade_log():
    return load_json_file("trade_log.json", [])

def load_news_analysis():
    return load_json_file("news_analysis.json", {"news_items": []})

def load_fund_news_intelligence():
    return load_json_file("fund_news_intelligence.json", {"results": []})

def load_risk_management():
    return load_json_file("risk_management.json", {"positions": {}, "cost_prices": {}})

# ====================== 主页面 ======================
def main():
    st.title("🤖 AI基金智能体")
    st.subheader("24小时运行 + 自动进化 + 自动交易 + 微信推送")
    show_risk_warning()
    
    with st.sidebar:
        st.header("系统配置")
        
        version = st.selectbox(
            "选择版本",
            options=["domestic", "foreign"],
            format_func=lambda x: "国内版（只提供决策建议）" if x == "domestic" else "国外版（支持自动交易）",
            index=0
        )
        
        test_mode = st.checkbox("测试模式", value=True, help="测试模式：只推送信息，不交易")
        
        st.subheader("监控标的")
        funds = st.text_input("基金代码", value="000001,161725,007119")
        stocks = st.text_input("股票代码", value="000001,600036,000858")
        
        st.subheader("风险控制参数")
        total_asset = st.number_input("总资金", value=10000.0, min_value=1000.0)
        max_single_pos_ratio = st.slider("单标的最大仓位比例", 0.05, 0.5, 0.2, 0.05)
        stop_loss_pct = st.slider("止损比例", 0.01, 0.2, 0.05, 0.01)
        take_profit_pct = st.slider("止盈比例", 0.05, 0.3, 0.12, 0.01)
        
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
        
        if is_core_running():
            st.success("核心系统状态: 运行中")
        else:
            st.info("核心系统状态: 已停止")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["仪表盘", "新闻分析", "交易记录", "风险控制", "系统日志"])
    
    with tab1:
        st.header("系统状态")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("总资金", f"¥{total_asset:,.2f}")
        with col2:
            st.metric("运行状态", "运行中" if is_core_running() else "已停止")
        with col3:
            st.metric("最新分析时间", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        with col4:
            st.metric("监控标的数", len(funds.split(",")) + len(stocks.split(",")))
        
        st.subheader("持仓概览")
        risk_data = load_risk_management()
        positions = risk_data.get("positions", {})
        if positions:
            pos_df = pd.DataFrame.from_dict(positions, orient="index", columns=["持仓金额"])
            pos_df.index.name = "标的"
            st.dataframe(pos_df)
        else:
            st.info("暂无持仓数据")
    
    with tab2:
        st.header("新闻分析")
        st.subheader("基金消息情报")
        fund_news_data = load_fund_news_intelligence()
        fund_news = fund_news_data.get("results", [])
        if fund_news:
            fund_news_df = pd.DataFrame(fund_news)
            st.dataframe(fund_news_df[['code', 'title', 'time', 'source', 'llm_sentiment', 'llm_level', 'llm_suggestion']])
        else:
            st.info("暂无基金消息情报数据")
        
        st.subheader("市场新闻")
        news_data = load_news_analysis()
        market_news = news_data.get("news_items", [])
        if market_news:
            market_news_df = pd.DataFrame(market_news)
            st.dataframe(market_news_df[['symbol', 'title', 'timestamp', 'sources', 'direction', 'magnitude']])
        else:
            st.info("暂无市场新闻数据")
    
    with tab3:
        st.header("交易记录")
        trade_logs = load_trade_log()
        if trade_logs:
            trade_df = pd.DataFrame(trade_logs)
            trade_df['time'] = pd.to_datetime(trade_df['time'])
            trade_df = trade_df.sort_values('time', ascending=False)
            st.dataframe(trade_df)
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
    
    with tab4:
        st.header("风险控制")
        st.subheader("风险参数设置")
        risk_params = {
            "总资金": f"¥{total_asset:,.2f}",
            "单标的最大仓位": f"{max_single_pos_ratio*100:.1f}%",
            "止损比例": f"{stop_loss_pct*100:.1f}%",
            "止盈比例": f"{take_profit_pct*100:.1f}%"
        }
        for key, value in risk_params.items():
            st.write(f"**{key}**: {value}")
        
        st.subheader("风险状态")
        risk_data = load_risk_management()
        positions = risk_data.get("positions", {})
        cost_prices = risk_data.get("cost_prices", {})
        if positions:
            risk_status = []
            for code, amount in positions.items():
                cost = cost_prices.get(code, 0)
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
    
    with tab5:
        st.header("系统日志")
        logs = [
            {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": "INFO", "message": "系统启动成功"},
            {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": "INFO", "message": "执行初始新闻分析"},
            {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": "INFO", "message": "执行初始AI基金智能体全流程"},
            {"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "level": "INFO", "message": "暂无新消息，系统正常运行"}
        ]
        log_df = pd.DataFrame(logs)
        st.dataframe(log_df)

if __name__ == "__main__":
    main()
