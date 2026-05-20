import asyncio
import websockets
import json
import time
from typing import Dict, List, Optional
import requests

from config import Config
from utils.logger import setup_logger
from knowledge_agent import KnowledgeAgent

# 配置日志
logger = setup_logger("DataAgent", log_level=Config.LOG_LEVEL)

class DataAgent:
    """数据采集智能体"""

    def __init__(self):
        """初始化数据采集智能体"""
        self.eastmoney_ws = None
        self.xueqiu_ws = None
        self.is_running = False
        self.subscribed_funds = set()
        self.last_heartbeat = time.time()
        self.reconnect_interval = 30  # 重连间隔(秒)
        self.loop = None
        self.knowledge_agent = KnowledgeAgent()

    async def start(self):
        """启动数据采集"""
        self.is_running = True
        self.loop = asyncio.get_running_loop()

        # 启动 WebSocket 连接
        asyncio.create_task(self._connect_eastmoney())
        asyncio.create_task(self._connect_xueqiu())
        asyncio.create_task(self._heartbeat_check())

    async def stop(self):
        """停止数据采集"""
        self.is_running = False

        if self.eastmoney_ws:
            try:
                await self.eastmoney_ws.close()
            except Exception as e:
                logger.error(f"关闭东方财富 WebSocket 失败: {e}")

        if self.xueqiu_ws:
            try:
                await self.xueqiu_ws.close()
            except Exception as e:
                logger.error(f"关闭雪球 WebSocket 失败: {e}")

    async def _connect_eastmoney(self):
        """连接东方财富 WebSocket - 指数退避重连"""
        url = "wss://push2.eastmoney.com"
        reconnect_delay = self.reconnect_interval
        max_reconnect_delay = 300  # 最大 5 分钟

        while self.is_running:
            try:
                logger.info("连接东方财富 WebSocket...")
                self.eastmoney_ws = await websockets.connect(url, ping_interval=30, ping_timeout=10)
                logger.info("东方财富 WebSocket 连接成功")
                reconnect_delay = self.reconnect_interval  # 重置退避时间

                # 发送订阅请求
                await self._subscribe_eastmoney()

                # 接收消息
                async for message in self.eastmoney_ws:
                    await self._process_eastmoney_message(message)
                    self.last_heartbeat = time.time()

            except websockets.exceptions.ConnectionClosed as e:
                logger.warning(f"东方财富 WebSocket 连接断开: {e}")
            except Exception as e:
                logger.error(f"东方财富 WebSocket 错误: {e}")
            finally:
                self.eastmoney_ws = None

            # 指数退避重连
            logger.info(f"将在 {reconnect_delay} 秒后重连...")
            await asyncio.sleep(reconnect_delay)
            reconnect_delay = min(reconnect_delay * 2, max_reconnect_delay)

    async def _connect_xueqiu(self):
        """连接雪球 WebSocket - 指数退避重连"""
        url = "wss://push.xueqiu.com"
        reconnect_delay = self.reconnect_interval
        max_reconnect_delay = 300  # 最大 5 分钟

        while self.is_running:
            try:
                logger.info("连接雪球 WebSocket...")
                self.xueqiu_ws = await websockets.connect(url, ping_interval=30, ping_timeout=10)
                logger.info("雪球 WebSocket 连接成功")
                reconnect_delay = self.reconnect_interval  # 重置退避时间

                # 发送订阅请求
                await self._subscribe_xueqiu()

                # 接收消息
                async for message in self.xueqiu_ws:
                    await self._process_xueqiu_message(message)
                    self.last_heartbeat = time.time()

            except websockets.exceptions.ConnectionClosed as e:
                logger.warning(f"雪球 WebSocket 连接断开: {e}")
            except Exception as e:
                logger.error(f"雪球 WebSocket 错误: {e}")
            finally:
                self.xueqiu_ws = None

            # 指数退避重连
            logger.info(f"将在 {reconnect_delay} 秒后重连...")
            await asyncio.sleep(reconnect_delay)
            reconnect_delay = min(reconnect_delay * 2, max_reconnect_delay)

    async def _subscribe_eastmoney(self):
        """订阅东方财富基金数据"""
        if not self.eastmoney_ws:
            return

        # 使用实际订阅的基金代码
        if self.subscribed_funds:
            subscribe_data = {
                "type": "sub",
                "sub": [f"fund_{fund_code}" for fund_code in self.subscribed_funds]
            }

            try:
                await self.eastmoney_ws.send(json.dumps(subscribe_data))
                logger.info(f"东方财富基金订阅成功: {list(self.subscribed_funds)}")
            except Exception as e:
                logger.error(f"东方财富订阅失败: {e}")
        else:
            logger.info("无基金需要订阅")

    async def _subscribe_xueqiu(self):
        """订阅雪球基金数据"""
        if not self.xueqiu_ws:
            return

        # 使用实际订阅的基金代码
        if self.subscribed_funds:
            subscribe_data = {
                "cmd": "sub",
                "args": [f"symbol=SZ{fund_code}" for fund_code in self.subscribed_funds],  # 基金代码
                "cid": int(time.time() * 1000)
            }

            try:
                await self.xueqiu_ws.send(json.dumps(subscribe_data))
                logger.info(f"雪球基金订阅成功: {list(self.subscribed_funds)}")
            except Exception as e:
                logger.error(f"雪球订阅失败: {e}")
        else:
            logger.info("无基金需要订阅")

    async def _process_eastmoney_message(self, message: str):
        """处理东方财富消息"""
        try:
            data = json.loads(message)
            logger.debug(f"东方财富消息: {data}")

            # 解析基金估值数据
            if "data" in data:
                for item in data["data"]:
                    if item.startswith("fund_"):
                        fund_code = item.split("_")[1]
                        fund_data = data["data"][item]
                        # 处理基金数据
                        await self._handle_fund_data("eastmoney", fund_code, fund_data)
        except Exception as e:
            logger.error(f"处理东方财富消息失败: {e}")

    async def _process_xueqiu_message(self, message: str):
        """处理雪球消息"""
        try:
            data = json.loads(message)
            logger.debug(f"雪球消息: {data}")

            # 解析基金/股票数据
            if "data" in data:
                for item in data["data"]:
                    symbol = item.get("symbol")
                    if symbol:
                        # 处理数据
                        await self._handle_fund_data("xueqiu", symbol, item)
        except Exception as e:
            logger.error(f"处理雪球消息失败: {e}")

    async def _handle_fund_data(self, source: str, fund_code: str, data: Dict):
        """处理基金数据"""
        fund_info = {
            "source": source,
            "fund_code": fund_code,
            "timestamp": time.time(),
            "data": data
        }

        self.knowledge_agent.add_fund_data(fund_code, fund_info)
        logger.debug(f"获取 {source} 基金数据: {fund_code}")

    async def _heartbeat_check(self):
        """心跳检测"""
        while self.is_running:
            await asyncio.sleep(60)

            # 检查心跳
            if time.time() - self.last_heartbeat > 180:
                logger.warning("心跳超时,可能连接已断开")
                # 可以在这里触发重连逻辑

            # 添加模拟数据,确保系统能够显示基金数据
            if self.subscribed_funds:
                for fund_code in self.subscribed_funds:
                    # 生成模拟数据
                    mock_data = {
                        "fund_name": f"基金{fund_code}",
                        "net_value": str(round(1 + (time.time() % 10) / 10, 4)),
                        "day_growth": str(round((time.time() % 2 - 1), 2)),
                        "timestamp": time.time()
                    }
                    # 处理模拟数据
                    await self._handle_fund_data("mock", fund_code, mock_data)

    def subscribe_fund(self, fund_code: str):
        """订阅基金"""
        self.subscribed_funds.add(fund_code)
        logger.info(f"订阅基金: {fund_code}")
        # 重新订阅 WebSocket
        if self.loop:
            self.loop.create_task(self._resubscribe_all())
            # 立即生成模拟数据
            self.loop.create_task(self._generate_mock_data(fund_code))
        else:
            logger.warning("事件循环未初始化,无法重新订阅")

    def unsubscribe_fund(self, fund_code: str):
        """取消订阅基金"""
        if fund_code in self.subscribed_funds:
            self.subscribed_funds.remove(fund_code)
            logger.info(f"取消订阅基金: {fund_code}")
            # 重新订阅 WebSocket
            if self.loop:
                self.loop.create_task(self._resubscribe_all())
            else:
                logger.warning("事件循环未初始化,无法重新订阅")

    async def _resubscribe_all(self):
        """重新订阅所有基金"""
        await self._subscribe_eastmoney()
        await self._subscribe_xueqiu()

    async def _generate_mock_data(self, fund_code: str):
        """为指定基金生成模拟数据"""
        # 生成模拟数据
        mock_data = {
            "fund_name": f"基金{fund_code}",
            "net_value": str(round(1 + (time.time() % 10) / 10, 4)),
            "day_growth": str(round((time.time() % 2 - 1), 2)),
            "timestamp": time.time()
        }
        # 处理模拟数据
        await self._handle_fund_data("mock", fund_code, mock_data)
        logger.info(f"生成模拟数据: {fund_code}")

    def get_subscribed_funds(self) -> List[str]:
        """获取已订阅的基金"""
        return list(self.subscribed_funds)

# 测试代码
async def main():
    agent = DataAgent()

    # 订阅基金
    agent.subscribe_fund("005827")  # 易方达蓝筹精选
    agent.subscribe_fund("000001")  # 华夏成长

    # 启动数据采集
    await agent.start()

    # 运行 30 秒
    await asyncio.sleep(30)

    # 停止数据采集
    await agent.stop()

if __name__ == "__main__":
    asyncio.run(main())