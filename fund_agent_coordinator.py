import asyncio
import json
import time
from typing import Dict, List, Optional
import pandas as pd

from config import Config
from utils.logger import setup_logger
from data_agent import DataAgent
from knowledge_agent import KnowledgeAgent
from analyze_agent import AnalyzeAgent
from compliance_agent import ComplianceAgent

logger = setup_logger("FundAgentCoordinator", log_level=Config.LOG_LEVEL)

class FundAgentCoordinator:
    """基金智能体协调器"""

    def __init__(self):
        """初始化协调器"""
        self.data_agent = DataAgent()
        self.knowledge_agent = self.data_agent.knowledge_agent
        self.analyze_agent = AnalyzeAgent()
        self.compliance_agent = ComplianceAgent()

        self.is_running = False
        self._tasks = []

    async def start(self):
        """启动协调器"""
        self.is_running = True

        # 启动数据采集智能体
        await self.data_agent.start()

        # 启动定时任务
        self._tasks.append(asyncio.create_task(self._schedule_tasks()))

        logger.info("基金智能体协调器已启动")

    async def stop(self):
        """停止协调器 - 优雅关闭所有子任务"""
        self.is_running = False

        # 取消所有后台任务
        for task in self._tasks:
            task.cancel()
            try:
                await asyncio.wait_for(asyncio.shield(task), timeout=5.0)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass
        self._tasks.clear()

        # 停止数据采集智能体
        await self.data_agent.stop()

        logger.info("基金智能体协调器已停止")
    
    async def _schedule_tasks(self):
        """调度定时任务"""
        while self.is_running:
            try:
                # 每5分钟清理过期数据
                await self._clean_expired_data()

                # 每10分钟执行策略分析
                await self._run_strategy_analysis()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"定时任务异常: {e}")

            # 等待下一次执行
            await asyncio.sleep(300)  # 5分钟
    
    async def _clean_expired_data(self):
        """清理过期数据"""
        try:
            expired_count = self.knowledge_agent.clean_expired_data()
            logger.info(f"清理了 {expired_count} 个过期数据")
        except Exception as e:
            logger.error(f"清理过期数据失败: {e}")
    
    async def _run_strategy_analysis(self):
        """执行策略分析"""
        try:
            # 获取所有基金数据
            fund_codes = list(self.knowledge_agent.fund_data.keys())
            
            for fund_code in fund_codes:
                # 获取基金数据
                fund_data = self.knowledge_agent.get_fund_data(fund_code)
                if fund_data:
                    # 创建测试数据（实际应用中应该使用真实数据）
                    test_data = self.analyze_agent.create_test_data(100)
                    
                    # 运行策略回测
                    strategies = ["double_ma", "macd", "grid", "momentum", "turtle", "bollinger", "rsi", "ml", "ml_advanced", "mean_reversion", "breakout"]
                    for strategy in strategies:
                        result = self.analyze_agent.run_backtest(strategy, test_data, {})
                        if "performance" in result:
                            logger.info(f"基金 {fund_code} {strategy} 策略回测结果: {result['performance']['total_return']:.2f}")
        except Exception as e:
            logger.error(f"执行策略分析失败: {e}")
    
    def subscribe_fund(self, fund_code: str):
        """订阅基金"""
        self.data_agent.subscribe_fund(fund_code)
        logger.info(f"订阅基金: {fund_code}")
    
    def unsubscribe_fund(self, fund_code: str):
        """取消订阅基金"""
        self.data_agent.unsubscribe_fund(fund_code)
        logger.info(f"取消订阅基金: {fund_code}")
    
    def get_fund_data(self, fund_code: str) -> Optional[Dict]:
        """获取基金数据"""
        return self.data_agent.knowledge_agent.get_fund_data(fund_code)
    
    def run_backtest(self, strategy_name: str, data: Dict, params: Dict) -> Dict:
        """运行策略回测"""
        df = pd.DataFrame(data)
        if "date" in df.columns:
            df.set_index("date", inplace=True)

        return self.analyze_agent.run_backtest(strategy_name, df, params)

    def generate_signal(self, strategy_name: str, data: Dict, params: Dict) -> Dict:
        """生成实盘信号"""
        df = pd.DataFrame(data)
        if "date" in df.columns:
            df.set_index("date", inplace=True)

        return self.analyze_agent.generate_signal(strategy_name, df, params)
    
    def check_compliance(self, content: str, source: str = None) -> Dict:
        """检查合规性"""
        return self.compliance_agent.check_compliance(content, source)
    
    def generate_compliant_content(self, content: str, source: str = None) -> Dict:
        """生成合规内容"""
        return self.compliance_agent.generate_compliant_content(content, source)
    
    def get_system_status(self) -> Dict:
        """获取系统状态"""
        return {
            "is_running": self.is_running,
            "subscribed_funds": self.data_agent.get_subscribed_funds(),
            "knowledge_stats": self.knowledge_agent.get_stats(),
            "timestamp": time.time()
        }

# 测试代码
async def main():
    coordinator = FundAgentCoordinator()
    
    # 启动协调器
    await coordinator.start()
    
    # 订阅基金
    coordinator.subscribe_fund("005827")  # 易方达蓝筹精选
    coordinator.subscribe_fund("000001")  # 华夏成长
    
    # 等待数据采集
    await asyncio.sleep(10)
    
    # 获取系统状态
    status = coordinator.get_system_status()
    print("系统状态:")
    print(json.dumps(status, ensure_ascii=False, indent=2))
    
    # 运行策略回测
    print("\n运行策略回测:")
    test_data = coordinator.analyze_agent.create_test_data(100)
    result = coordinator.run_backtest("double_ma", test_data.to_dict(), {"fast_period": 10, "slow_period": 20})
    print(json.dumps(result["performance"], indent=2))
    
    # 检查合规性
    print("\n检查合规性:")
    content = "易方达蓝筹精选基金必涨，保本保收益"
    compliance_result = coordinator.check_compliance(content, "东方财富网")
    print(json.dumps(compliance_result, ensure_ascii=False, indent=2))
    
    # 生成合规内容
    print("\n生成合规内容:")
    compliant_content = coordinator.generate_compliant_content(content, "东方财富网")
    print(compliant_content["processed_content"])
    
    # 运行 30 秒后停止
    await asyncio.sleep(30)
    await coordinator.stop()

if __name__ == "__main__":
    asyncio.run(main())