"""
配置管理模块
统一管理AI基金智能体的所有配置
"""
import os
from typing import List, Optional
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """配置类"""
    
    # Alpaca API 配置
    ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "your_alpaca_api_key")
    ALPACA_API_SECRET = os.getenv("ALPACA_API_SECRET", "your_alpaca_api_secret")
    ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
    
    # OpenAI API 配置
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your_openai_api_key")
    
    # 本地大模型配置
    LOCAL_MODEL_URL = os.getenv("LOCAL_MODEL_URL", "http://localhost:1234/v1")
    LOCAL_MODEL_API_KEY = os.getenv("LOCAL_MODEL_API_KEY", "dummy-key")
    
    # 微信推送配置
    SCKEY = os.getenv("SCKEY", "")
    
    # 运行模式
    TEST_MODE = os.getenv("TEST_MODE", "True").lower() == "true"
    VERSION = os.getenv("VERSION", "domestic")  # domestic/foreign
    
    # 交易配置
    SYMBOLS = os.getenv("SYMBOLS", "SPY,QQQ,VTI").split(",")
    POSITION_SIZE = int(os.getenv("POSITION_SIZE", "1"))
    MAX_DAILY_LOSS = float(os.getenv("MAX_DAILY_LOSS", "0.02"))
    
    # 风险控制配置
    TOTAL_ASSET = float(os.getenv("TOTAL_ASSET", "10000.0"))
    MAX_SINGLE_POS_RATIO = float(os.getenv("MAX_SINGLE_POS_RATIO", "0.2"))
    MAX_DRAWDOWN = float(os.getenv("MAX_DRAWDOWN", "0.07"))
    STOP_LOSS_PCT = float(os.getenv("STOP_LOSS_PCT", "0.05"))
    TAKE_PROFIT_PCT = float(os.getenv("TAKE_PROFIT_PCT", "0.12"))
    
    # 数据目录
    DATA_DIR = os.getenv("DATA_DIR", "./data")
    RAG_DIR = os.path.join(DATA_DIR, "rag")
    
    # 日志配置
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # 监控配置
    FUND_CODES = os.getenv("FUND_CODES", "").split(",") if os.getenv("FUND_CODES") else []
    STOCK_CODES = os.getenv("STOCK_CODES", "").split(",") if os.getenv("STOCK_CODES") else []
    
    # 定时任务配置
    TRADE_INTERVAL = int(os.getenv("TRADE_INTERVAL", "60"))  # 分钟
    NEWS_INTERVAL = int(os.getenv("NEWS_INTERVAL", "120"))  # 分钟
    FUND_NEWS_INTERVAL = int(os.getenv("FUND_NEWS_INTERVAL", "5"))  # 分钟
    EVOLUTION_TIME = os.getenv("EVOLUTION_TIME", "23:59")
    
    @classmethod
    def ensure_dirs(cls):
        """确保必要的目录存在"""
        os.makedirs(cls.DATA_DIR, exist_ok=True)
        os.makedirs(cls.RAG_DIR, exist_ok=True)
        os.makedirs(os.path.join(cls.RAG_DIR, "funds"), exist_ok=True)
        os.makedirs(os.path.join(cls.RAG_DIR, "announcements"), exist_ok=True)
        os.makedirs(os.path.join(cls.RAG_DIR, "news"), exist_ok=True)
    
    @classmethod
    def get_config_summary(cls) -> dict:
        """获取配置摘要（隐藏敏感信息）"""
        return {
            "test_mode": cls.TEST_MODE,
            "version": cls.VERSION,
            "symbols": cls.SYMBOLS,
            "data_dir": cls.DATA_DIR,
            "alpaca_configured": cls.ALPACA_API_KEY != "your_alpaca_api_key",
            "openai_configured": cls.OPENAI_API_KEY != "your_openai_api_key",
            "sckey_configured": bool(cls.SCKEY),
        }
