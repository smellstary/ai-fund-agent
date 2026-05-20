"""
日志工具模块 - 生产级版本
支持结构化 JSON 日志、日志轮转、多级别分离
"""
import logging
import sys
import json
from pathlib import Path
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
from typing import Optional


class JSONFormatter(logging.Formatter):
    """JSON 结构化日志格式化器"""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = self.formatException(record.exc_info)
        if hasattr(record, "extra_data"):
            log_entry["data"] = record.extra_data
        return json.dumps(log_entry, ensure_ascii=False)


class PlainFormatter(logging.Formatter):
    """可读格式 - 用于控制台"""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S")
        emoji = {
            "DEBUG": "🔍",
            "INFO": "ℹ️",
            "WARNING": "⚠️",
            "ERROR": "❌",
            "CRITICAL": "🔥",
        }.get(record.levelname, "•")
        return f"{timestamp} {emoji} [{record.name}] {record.getMessage()}"


def setup_logger(
    name: str = "ai_fund_agent",
    log_level: str = "INFO",
    log_dir: Optional[str] = None,
    json_format: bool = False,
) -> logging.Logger:
    """
    设置生产级日志记录器

    Args:
        name: 日志记录器名称
        log_level: 日志级别 (DEBUG/INFO/WARNING/ERROR/CRITICAL)
        log_dir: 日志文件目录，None 则只输出到控制台
        json_format: 是否使用 JSON 格式（生产环境推荐 True）

    Returns:
        配置好的日志记录器
    """
    logger = logging.getLogger(name)

    # 避免重复添加处理器
    if logger.handlers:
        return logger

    level = getattr(logging, log_level.upper(), logging.INFO)
    logger.setLevel(level)

    # 控制台输出 - 使用可读格式
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(PlainFormatter())
    logger.addHandler(console_handler)

    # 文件输出 - 按日期轮转
    if log_dir:
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)

        # 所有级别日志 - 按天轮转，保留 30 天
        all_handler = TimedRotatingFileHandler(
            log_path / f"{name}.log",
            when="midnight",
            interval=1,
            backupCount=30,
            encoding="utf-8",
        )
        all_handler.setLevel(logging.DEBUG)
        all_handler.setFormatter(
            JSONFormatter() if json_format else logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(all_handler)

        # 错误级别单独文件 - 便于快速排查
        error_handler = TimedRotatingFileHandler(
            log_path / f"{name}_errors.log",
            when="midnight",
            interval=1,
            backupCount=90,
            encoding="utf-8",
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(
            JSONFormatter() if json_format else logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(error_handler)

    return logger
