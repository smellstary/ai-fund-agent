"""
AI基金智能体 - 主入口文件
"""
import asyncio
import sys
from config import Config
from utils.logger import setup_logger
from fund_agent_coordinator import FundAgentCoordinator

def main():
    """主函数"""
    # 初始化配置
    Config.ensure_dirs()
    
    # 设置日志
    logger = setup_logger(
        "ai_fund_agent",
        log_level=Config.LOG_LEVEL,
        log_dir=Config.DATA_DIR
    )
    
    logger.info("=" * 60)
    logger.info("🤖 AI 基金智能体启动中...")
    logger.info("=" * 60)
    
    # 输出配置摘要
    config_summary = Config.get_config_summary()
    logger.info(f"配置摘要: {config_summary}")
    
    # 检查必要配置
    if not config_summary["alpaca_configured"] and Config.VERSION == "foreign":
        logger.warning("⚠️  Alpaca API未配置，国外版交易功能不可用")
    
    if not config_summary["sckey_configured"]:
        logger.warning("⚠️  Server酱SCKEY未配置，微信推送功能不可用")
    
    # 风险提示
    logger.warning("=" * 60)
    logger.warning("⚠️  风险提示（请务必阅读）")
    logger.warning("=" * 60)
    logger.warning("1. 本系统仅供学习和研究使用")
    logger.warning("2. 不构成任何投资建议")
    logger.warning("3. 投资有风险，入市需谨慎")
    logger.warning("4. 建议先在测试模式充分验证")
    logger.warning("=" * 60)
    
    # 创建协调器
    coordinator = FundAgentCoordinator()
    
    # 订阅一些默认基金（示例）
    default_funds = ["005827", "000001"]
    for fund_code in default_funds:
        coordinator.subscribe_fund(fund_code)
    logger.info(f"已订阅默认基金: {default_funds}")
    
    try:
        # 启动协调器
        asyncio.run(coordinator.start())
        
        # 保持运行
        logger.info("AI基金智能体已启动，按 Ctrl+C 停止")
        
    except KeyboardInterrupt:
        logger.info("收到停止信号，正在关闭...")
        asyncio.run(coordinator.stop())
        logger.info("AI基金智能体已安全关闭")
    except Exception as e:
        logger.error(f"系统运行出错: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
