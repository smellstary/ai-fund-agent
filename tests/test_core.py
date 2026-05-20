"""
测试套件 - AI 基金智能体系统
运行: pytest tests/ -v --tb=short
"""
import pytest
import json
import time
import asyncio
from unittest.mock import patch, MagicMock

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


# ==================== Config 测试 ====================

class TestConfig:
    def test_default_fund_codes(self):
        """测试默认基金代码"""
        from config import Config
        assert isinstance(Config.FUND_CODES, list)
        assert len(Config.FUND_CODES) > 0

    def test_default_stock_codes(self):
        """测试默认股票代码"""
        from config import Config
        assert isinstance(Config.STOCK_CODES, list)

    def test_ensure_dirs(self):
        """测试目录创建"""
        from config import Config
        Config.ensure_dirs()
        assert Config.DATA_DIR.exists()
        assert Config.LOG_DIR.exists()
        assert Config.RAG_DIR.exists()

    def test_config_summary_hides_secrets(self):
        """测试配置摘要不泄露密钥"""
        from config import Config
        summary = Config.get_config_summary()
        # 敏感字段应该是布尔标志，不是实际值
        assert isinstance(summary.get("alpaca_configured"), bool)
        assert isinstance(summary.get("openai_configured"), bool)

    def test_validate_returns_list(self):
        """测试验证返回警告列表"""
        from config import Config
        warnings = Config.validate()
        assert isinstance(warnings, list)


# ==================== KnowledgeAgent 测试 ====================

class TestKnowledgeAgent:
    @pytest.fixture
    def agent(self, tmp_path):
        from knowledge_agent import KnowledgeAgent
        return KnowledgeAgent(data_dir=str(tmp_path))

    def test_add_fund_data(self, agent):
        """测试添加基金数据"""
        data = {"net_value": "1.5", "day_growth": "0.05"}
        result = agent.add_fund_data("005827", data)
        assert result is True
        assert "005827" in agent.fund_data

    def test_add_duplicate_fund_data(self, agent):
        """测试重复数据去重"""
        data = {"net_value": "1.5", "day_growth": "0.05"}
        agent.add_fund_data("005827", data)
        result = agent.add_fund_data("005827", data)
        assert result is False

    def test_get_fund_data(self, agent):
        """测试获取基金数据"""
        data = {"net_value": "1.5", "day_growth": "0.05"}
        agent.add_fund_data("005827", data)
        result = agent.get_fund_data("005827")
        assert result is not None
        assert result["net_value"] == "1.5"

    def test_get_nonexistent_fund(self, agent):
        """测试获取不存在的基金"""
        result = agent.get_fund_data("999999")
        assert result is None or result == {}

    def test_search_fund(self, agent):
        """测试搜索基金"""
        data = {"fund_name": "易方达蓝筹精选", "net_value": "1.5"}
        agent.add_fund_data("005827", data)
        results = agent.search_fund("易方达")
        assert len(results) > 0

    def test_clean_expired_data(self, agent):
        """测试清理过期数据"""
        agent.cache_ttl = 1  # 1秒过期
        data = {"net_value": "1.5"}
        agent.add_fund_data("005827", data)
        time.sleep(1.1)
        expired = agent.clean_expired_data()
        assert expired >= 1

    def test_stats(self, agent):
        """测试统计信息"""
        stats = agent.get_stats()
        assert "fund_count" in stats
        assert "announcement_count" in stats
        assert "news_count" in stats


# ==================== ComplianceAgent 测试 ====================

class TestComplianceAgent:
    @pytest.fixture
    def agent(self):
        from compliance_agent import ComplianceAgent
        return ComplianceAgent()

    def test_forbidden_word_detection(self, agent):
        """测试违禁词检测"""
        result = agent.check_compliance("这只基金必涨，保本保收益！")
        assert result["is_compliant"] is False

    def test_compliant_content(self, agent):
        """测试合规内容"""
        result = agent.check_compliance("基金净值今日上涨 0.5%", "东方财富网")
        assert result["is_compliant"] is True

    def test_source_whitelist(self, agent):
        """测试数据源白名单"""
        assert agent.check_source("东方财富网") is True
        assert agent.check_source("未知来源") is False

    def test_risk_warning_injection(self, agent):
        """测试风险警告注入"""
        compliant = agent.generate_compliant_content("某基金上涨 0.5%", "东方财富网")
        assert "processed_content" in compliant


# ==================== AnalyzeAgent 测试 ====================

class TestAnalyzeAgent:
    @pytest.fixture
    def agent(self):
        from analyze_agent import AnalyzeAgent
        return AnalyzeAgent()

    @pytest.fixture
    def sample_data(self, agent):
        return agent.create_test_data(100)

    def test_create_test_data(self, agent):
        """测试创建测试数据"""
        data = agent.create_test_data(50)
        assert len(data) == 50
        assert "close" in data.columns

    def test_double_ma_strategy(self, agent, sample_data):
        """测试双均线策略"""
        result = agent.run_backtest("double_ma", sample_data, {
            "fast_period": 10, "slow_period": 20
        })
        assert "performance" in result
        assert "total_return" in result["performance"]

    def test_macd_strategy(self, agent, sample_data):
        """测试MACD策略"""
        result = agent.run_backtest("macd", sample_data, {
            "fast_period": 12, "slow_period": 26, "signal_period": 9
        })
        assert "performance" in result

    def test_rsi_strategy(self, agent, sample_data):
        """测试RSI策略"""
        result = agent.run_backtest("rsi", sample_data, {
            "period": 14, "overbought": 70, "oversold": 30
        })
        assert "performance" in result

    def test_generate_signal(self, agent, sample_data):
        """测试信号生成"""
        signal = agent.generate_signal("double_ma", sample_data, {
            "fast_period": 10, "slow_period": 20
        })
        assert "latest_signal" in signal

    def test_nonexistent_strategy(self, agent, sample_data):
        """测试不存在的策略"""
        result = agent.run_backtest("nonexistent", sample_data, {})
        assert "error" in result

    def test_bollinger_strategy(self, agent, sample_data):
        """测试布林带策略"""
        result = agent.run_backtest("bollinger", sample_data, {
            "period": 20, "std_dev": 2
        })
        assert "performance" in result

    def test_grid_strategy(self, agent, sample_data):
        """测试网格策略"""
        result = agent.run_backtest("grid", sample_data, {
            "grid_spacing": 0.05,
            "base_price": sample_data['close'].iloc[0]
        })
        assert "performance" in result


# ==================== Retry 装饰器测试 ====================

class TestRetry:
    @pytest.mark.asyncio
    async def test_retry_success(self):
        """测试重试最终成功"""
        from utils.retry import retry

        call_count = 0

        @retry(max_retries=3, backoff_base=0.01)
        async def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("临时错误")
            return "success"

        result = await flaky_func()
        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_retry_exhausted(self):
        """测试重试耗尽"""
        from utils.retry import retry, RetryError

        @retry(max_retries=2, backoff_base=0.01)
        async def always_fail():
            raise RuntimeError("永久错误")

        with pytest.raises(RetryError):
            await always_fail()

    def test_sync_retry(self):
        """测试同步重试"""
        from utils.retry import retry, RetryError
        import time

        call_count = 0

        @retry(max_retries=2, backoff_base=0.01)
        def flaky_sync():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("临时错误")
            return "ok"

        result = flaky_sync()
        assert result == "ok"
        assert call_count == 2


# ==================== Logger 测试 ====================

class TestLogger:
    def test_setup_logger(self, tmp_path):
        """测试日志设置"""
        import logging
        from utils.logger import setup_logger

        logger = setup_logger("TestLogger", log_level="DEBUG", log_dir=str(tmp_path))
        assert isinstance(logger, logging.Logger)
        assert logger.level == logging.DEBUG
