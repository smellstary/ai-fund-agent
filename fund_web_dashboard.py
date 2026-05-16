import streamlit as st
import json
import time
import asyncio
import threading
import logging
from fund_agent_coordinator import FundAgentCoordinator

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('FundWebDashboard')

# 配置页面
st.set_page_config(
    page_title="基金智能体监控面板",
    page_icon="📊",
    layout="wide"
)

# 使用会话状态保存协调器实例
# 确保会话状态正确初始化
if 'coordinator' not in st.session_state:
    st.session_state['coordinator'] = None
if 'coordinator_thread' not in st.session_state:
    st.session_state['coordinator_thread'] = None
if 'loop' not in st.session_state:
    st.session_state['loop'] = None

# 直接在主线程中初始化协调器
if 'coordinator' not in st.session_state:
    st.session_state['coordinator'] = None

# 只在协调器不存在时创建新实例
if st.session_state['coordinator'] is None:
    try:
        # 创建协调器实例
        coordinator = FundAgentCoordinator()
        
        # 创建并设置事件循环
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # 启动协调器
        loop.run_until_complete(coordinator.start())
        
        # 更新会话状态
        st.session_state['coordinator'] = coordinator
        logger.info("协调器启动成功")
    except Exception as e:
        logger.error(f"启动协调器失败: {e}")
        st.session_state['coordinator'] = None

# 页面标题
st.title("📊 基金智能体监控面板")

# 侧边栏
with st.sidebar:
    st.header("系统控制")
    
    # 基金订阅
    fund_code = st.text_input("基金代码", "005827")
    if st.button("订阅基金"):
        if st.session_state['coordinator'] and st.session_state['coordinator'].is_running:
            st.session_state['coordinator'].subscribe_fund(fund_code)
            st.success(f"已订阅基金: {fund_code}")
        else:
            st.error("系统未启动")
    
    if st.button("取消订阅"):
        if st.session_state['coordinator'] and st.session_state['coordinator'].is_running:
            st.session_state['coordinator'].unsubscribe_fund(fund_code)
            st.success(f"已取消订阅基金: {fund_code}")
        else:
            st.error("系统未启动")
    
    # 系统状态
    if st.button("刷新系统状态"):
        if st.session_state['coordinator'] and st.session_state['coordinator'].is_running:
            status = st.session_state['coordinator'].get_system_status()
            st.json(status)
        else:
            st.error("系统未启动")

# 主内容区
tab1, tab2, tab3, tab4 = st.tabs(["实时行情", "策略分析", "合规检查", "系统状态"])

# 实时行情
tab1.subheader("实时行情")

# 实时数据展示
if st.session_state['coordinator'] and st.session_state['coordinator'].is_running:
    # 模拟实时数据
    st.write("基金实时估值数据")
    
    # 显示订阅的基金
    subscribed_funds = st.session_state['coordinator'].data_agent.get_subscribed_funds()
    if subscribed_funds:
        for fund_code in subscribed_funds:
            fund_data = st.session_state['coordinator'].get_fund_data(fund_code)
            if fund_data:
                st.write(f"**{fund_code}**: {fund_data}")
            else:
                st.write(f"**{fund_code}**: 暂无数据")
    else:
        st.write("暂无订阅的基金")
else:
    st.write("系统启动中...")

# 策略分析
tab2.subheader("策略分析")

# 策略选择
strategy = st.selectbox("选择策略", ["double_ma", "macd", "grid", "momentum", "turtle", "bollinger", "rsi", "ml", "ml_advanced", "mean_reversion", "breakout", "volume_weighted"])

# 运行回测
if st.button("运行回测"):
    if st.session_state['coordinator'] and st.session_state['coordinator'].is_running:
        test_data = st.session_state['coordinator'].analyze_agent.create_test_data(100)
        result = st.session_state['coordinator'].run_backtest(strategy, test_data.to_dict(), {})
        if "performance" in result:
            st.write("回测结果:")
            st.json(result["performance"])
        else:
            st.error("回测失败")
    else:
        st.error("系统未启动")

# 合规检查
tab3.subheader("合规检查")

# 输入内容
content = st.text_area("输入内容", "易方达蓝筹精选基金必涨，保本保收益")
source = st.text_input("信息来源", "东方财富网")

# 检查合规性
if st.button("检查合规性"):
    if st.session_state['coordinator'] and st.session_state['coordinator'].is_running:
        result = st.session_state['coordinator'].check_compliance(content, source)
        st.write("合规检查结果:")
        st.json(result)
        
        # 生成合规内容
        compliant_content = st.session_state['coordinator'].generate_compliant_content(content, source)
        st.write("合规内容:")
        st.write(compliant_content["processed_content"])
    else:
        st.error("系统未启动")

# 系统状态
tab4.subheader("系统状态")

# 显示系统状态
if st.button("获取系统状态"):
    if st.session_state['coordinator'] and st.session_state['coordinator'].is_running:
        status = st.session_state['coordinator'].get_system_status()
        st.json(status)
    else:
        st.error("系统未启动")

# 自动刷新
st.sidebar.markdown("---")
st.sidebar.write("自动刷新: 每15秒")

# 使用 JavaScript 实现自动刷新
st.components.v1.html("""
<script>
setTimeout(function() {
    window.location.reload();
}, 15000);
</script>
""", height=0)