"""
指数退避重试装饰器
生产级网络请求容错工具
"""
import asyncio
import functools
import random
from typing import Callable, Optional, Tuple, Type

from .logger import setup_logger

logger = setup_logger("Retry")


class RetryError(Exception):
    """重试耗尽异常"""
    def __init__(self, message: str, last_error: Optional[Exception] = None):
        super().__init__(message)
        self.last_error = last_error


def retry(
    max_retries: int = 3,
    backoff_base: float = 1.0,
    backoff_max: float = 60.0,
    jitter: bool = True,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
):
    """
    指数退避重试装饰器（同步/异步通用）

    Args:
        max_retries: 最大重试次数（不含首次调用）
        backoff_base: 基础退避秒数
        backoff_max: 最大退避秒数
        jitter: 是否添加随机抖动（防止惊群效应）
        exceptions: 触发重试的异常类型元组
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    if attempt == max_retries:
                        break
                    delay = min(backoff_base * (2 ** attempt), backoff_max)
                    if jitter:
                        delay *= random.uniform(0.5, 1.5)
                    logger.warning(
                        f"{func.__name__} 第 {attempt + 1} 次重试失败: {e}，"
                        f"将在 {delay:.1f}s 后重试"
                    )
                    await asyncio.sleep(delay)
            raise RetryError(
                f"{func.__name__} 重试 {max_retries} 次后仍失败",
                last_error=last_error
            )

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            import time
            last_error = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    if attempt == max_retries:
                        break
                    delay = min(backoff_base * (2 ** attempt), backoff_max)
                    if jitter:
                        delay *= random.uniform(0.5, 1.5)
                    logger.warning(
                        f"{func.__name__} 第 {attempt + 1} 次重试失败: {e}，"
                        f"将在 {delay:.1f}s 后重试"
                    )
                    time.sleep(delay)
            raise RetryError(
                f"{func.__name__} 重试 {max_retries} 次后仍失败",
                last_error=last_error
            )

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator
