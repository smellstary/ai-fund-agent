"""
配置管理 - 生产级安全版本
支持环境变量、.env 文件、类型校验和默认值
"""
import os
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()


class Config:
    """统一配置管理 - 所有敏感信息通过环境变量管理"""

    # ==================== 目录配置 ====================
    BASE_DIR = Path(__file__).resolve().parent
    DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
    LOG_DIR = Path(os.getenv("LOG_DIR", str(BASE_DIR / "logs")))
    RAG_DIR = Path(os.getenv("RAG_DIR", str(DATA_DIR / "rag")))

    # ==================== 运行模式 ====================
    TEST_MODE: bool = os.getenv("TEST_MODE", "true").lower() in ("true", "1", "yes")
    VERSION: str = os.getenv("VERSION", "domestic").lower()

    # ==================== 交易配置 ====================
    SYMBOLS: List[str] = [s.strip() for s in os.getenv("SYMBOLS", "SPY,QQQ,VTI").split(",")]
    POSITION_SIZE: int = int(os.getenv("POSITION_SIZE", "1"))
    MAX_DAILY_LOSS: float = float(os.getenv("MAX_DAILY_LOSS", "0.02"))
    TOTAL_ASSET: float = float(os.getenv("TOTAL_ASSET", "10000.0"))
    MAX_SINGLE_POS_RATIO: float = float(os.getenv("MAX_SINGLE_POS_RATIO", "0.2"))
    MAX_DRAWDOWN: float = float(os.getenv("MAX_DRAWDOWN", "0.07"))
    STOP_LOSS_PCT: float = float(os.getenv("STOP_LOSS_PCT", "0.05"))
    TAKE_PROFIT_PCT: float = float(os.getenv("TAKE_PROFIT_PCT", "0.12"))

    # ==================== API 配置（敏感） ====================
    ALPACA_API_KEY: str = os.getenv("ALPACA_API_KEY", "")
    ALPACA_API_SECRET: str = os.getenv("ALPACA_API_SECRET", "")
    ALPACA_BASE_URL: str = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")

    # ==================== LLM 配置 ====================
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    USE_LOCAL_LLM: bool = os.getenv("USE_LOCAL_LLM", "false").lower() in ("true", "1")
    LOCAL_LLM_BASE_URL: str = os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:1234/v1")
    LOCAL_LLM_MODEL: str = os.getenv("LOCAL_LLM_MODEL", "local-model")

    # ==================== 微信推送 ====================
    SCKEY: str = os.getenv("SCKEY", "")

    # ==================== 监控标的 ====================
    FUND_CODES: List[str] = [s.strip() for s in os.getenv("FUND_CODES", "000001,161725,007119").split(",") if s.strip()]
    STOCK_CODES: List[str] = [s.strip() for s in os.getenv("STOCK_CODES", "").split(",") if s.strip()]

    # ==================== 网络配置 ====================
    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "15"))
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    RETRY_BACKOFF: int = int(os.getenv("RETRY_BACKOFF", "2"))

    # ==================== 日志 ====================
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # ==================== 新闻 API ====================
    NEWS_API_KEY: str = os.getenv("NEWS_API_KEY", "")

    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        for d in [cls.DATA_DIR, cls.LOG_DIR, cls.RAG_DIR]:
            d.mkdir(parents=True, exist_ok=True)

    @classmethod
    def validate(cls) -> List[str]:
        """验证配置完整性，返回警告列表"""
        warnings = []
        if cls.VERSION == "foreign" and not cls.ALPACA_API_KEY:
            warnings.append("⚠️ 国外版需要配置 Alpaca API 密钥")
        if not cls.SCKEY:
            warnings.append("ℹ️ 微信推送未配置 (SCKEY)")
        if not cls.OPENAI_API_KEY and not cls.USE_LOCAL_LLM:
            warnings.append("⚠️ 未配置 LLM API，AI 功能不可用")
        if cls.TEST_MODE:
            warnings.append("ℹ️ 当前处于测试模式")
        return warnings

    @classmethod
    def get_config_summary(cls) -> dict:
        """获取配置摘要（隐藏敏感信息）"""
        return {
            "version": cls.VERSION,
            "test_mode": cls.TEST_MODE,
            "symbols": cls.SYMBOLS,
            "fund_codes": cls.FUND_CODES,
            "stock_codes": cls.STOCK_CODES,
            "alpaca_configured": bool(cls.ALPACA_API_KEY),
            "openai_configured": bool(cls.OPENAI_API_KEY),
            "sckey_configured": bool(cls.SCKEY),
            "use_local_llm": cls.USE_LOCAL_LLM,
            "total_asset": cls.TOTAL_ASSET,
            "max_daily_loss": cls.MAX_DAILY_LOSS,
            "data_dir": str(cls.DATA_DIR),
            "log_level": cls.LOG_LEVEL,
        }
