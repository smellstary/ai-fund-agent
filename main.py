"""
AI基金智能体系统 - 主入口
生产级版本：完善的异步生命周期管理、优雅关闭、信号处理
"""
import asyncio
import signal
import sys
import os

from config import Config
from utils.logger import setup_logger
from fund_agent_coordinator import FundAgentCoordinator

# 初始化日志
logger = setup_logger("Main", log_level=Config.LOG_LEVEL)


class Application:
    """应用程序生命周期管理"""

    def __init__(self):
        self.coordinator: FundAgentCoordinator | None = None
        self._shutdown_event = asyncio.Event()

    async def start(self):
        """启动应用"""
        logger.info("=" * 60)
        logger.info("AI 基金智能体系统启动中...")
        logger.info(f"版本: {Config.VERSION}")
        logger.info(f"测试模式: {Config.TEST_MODE}")
        logger.info("=" * 60)

        # 确保数据目录存在
        Config.ensure_dirs()

        # 验证配置
        warnings = Config.validate()
        for w in warnings:
            logger.warning(w)

        # 启动协调器
        self.coordinator = FundAgentCoordinator()
        await self.coordinator.start()

        # 订阅配置的基金
        for fund_code in Config.FUND_CODES:
            if fund_code:
                self.coordinator.subscribe_fund(fund_code)
                logger.info(f"自动订阅基金: {fund_code}")

        logger.info("系统启动完成")

    async def run(self):
        """运行直到收到关闭信号"""
        await self._shutdown_event.wait()

    async def shutdown(self):
        """优雅关闭"""
        logger.info("系统关闭中...")

        if self.coordinator:
            try:
                await asyncio.wait_for(self.coordinator.stop(), timeout=10.0)
            except asyncio.TimeoutError:
                logger.error("协调器停止超时，强制退出")
            except Exception as e:
                logger.error(f"协调器停止异常: {e}")

        self._shutdown_event.set()
        logger.info("系统已关闭")

    def setup_signal_handlers(self, loop: asyncio.AbstractEventLoop):
        """注册系统信号处理"""
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(
                sig,
                lambda s=sig: asyncio.create_task(self._handle_signal(s)),
            )

    async def _handle_signal(self, sig: signal.Signals):
        """处理系统信号"""
        logger.info(f"收到信号 {sig.name}，准备关闭...")
        await self.shutdown()


async def main():
    """主函数"""
    app = Application()

    try:
        await app.start()
    except Exception as e:
        logger.error(f"启动失败: {e}", exc_info=True)
        sys.exit(1)

    loop = asyncio.get_running_loop()
    app.setup_signal_handlers(loop)

    try:
        await app.run()
    except asyncio.CancelledError:
        logger.info("主循环被取消")
    finally:
        await app.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("用户中断 (Ctrl+C)")
