import json
import time
from typing import Dict, List, Optional
import re

from config import Config
from utils.logger import setup_logger

# 配置日志
logger = setup_logger("ComplianceAgent", log_level=Config.LOG_LEVEL)

class ComplianceAgent:
    """合规校验智能体"""

    def __init__(self):
        """初始化合规校验智能体"""
        # 禁止词汇列表
        self.forbidden_words = [
            "保本", "保收益", "必涨", "必赚", "稳赚", "无风险",
            "绝对", "保证", "100%", "稳赢", "必胜", "一定涨",
            "必定", "必然", "稳赚不赔", "零风险", "高收益", "低风险"
        ]

        # 权威信息来源白名单
        self.authoritative_sources = [
            "东方财富网", "雪球", "同花顺", "新浪财经", "腾讯财经",
            "网易财经", "证券时报", "上海证券报", "中国证券报",
            "证券日报", "Wind", "Choice", "东方证券", "中信证券",
            "华泰证券", "国泰君安", "海通证券", "广发证券", "招商证券"
        ]

        # 风险提示模板
        self.risk_warning = "本信息仅供参考,不构成投资建议,投资有风险,入市需谨慎"

    def check_compliance(self, content: str, source: str = None) -> Dict:
        """检查内容合规性"""
        issues = []

        # 检查禁止词汇
        forbidden_issues = self._check_forbidden_words(content)
        if forbidden_issues:
            issues.extend(forbidden_issues)

        # 检查信息来源
        source_issues = self._check_source(source)
        if source_issues:
            issues.extend(source_issues)

        # 检查风险提示
        risk_issues = self._check_risk_warning(content)
        if risk_issues:
            issues.extend(risk_issues)

        # 生成合规报告
        is_compliant = len(issues) == 0

        return {
            "is_compliant": is_compliant,
            "issues": issues,
            "risk_warning": self.risk_warning,
            "timestamp": time.time()
        }

    def _check_forbidden_words(self, content: str) -> List[str]:
        """检查禁止词汇"""
        issues = []

        for word in self.forbidden_words:
            if word in content:
                issues.append(f"使用了禁止词汇: {word}")

        return issues

    def _check_source(self, source: str) -> List[str]:
        """检查信息来源"""
        issues = []

        if source:
            # 检查来源是否在白名单中
            is_authoritative = any(authoritative in source for authoritative in self.authoritative_sources)
            if not is_authoritative:
                issues.append(f"信息来源非权威: {source}")
        else:
            issues.append("缺少信息来源")

        return issues

    def _check_risk_warning(self, content: str) -> List[str]:
        """检查风险提示（仅对投资建议类内容生效）"""
        issues = []

        # 仅当内容包含投资建议相关词汇时才检查风险提示
        investment_keywords = ["建议", "推荐", "买入", "卖出", "持仓", "加仓", "减仓", "必涨", "保收益"]
        if any(kw in content for kw in investment_keywords):
            if self.risk_warning not in content:
                issues.append("缺少风险提示")

        return issues

    def check_source(self, source: str) -> bool:
        """公开方法：检查数据来源是否在白名单中"""
        if not source:
            return False
        return any(s in source for s in self.authoritative_sources)

    def generate_compliant_content(self, content: str, source: str = None) -> Dict:
        """生成合规内容"""
        # 检查合规性
        compliance_result = self.check_compliance(content, source)

        # 处理禁止词汇
        processed_content = content
        for word in self.forbidden_words:
            processed_content = processed_content.replace(word, "[禁止词汇]")

        # 添加风险提示
        if self.risk_warning not in processed_content:
            processed_content += f"\n\n{self.risk_warning}"

        # 添加上来源说明
        if source:
            processed_content += f"\n\n信息来源: {source}"

        return {
            "original_content": content,
            "processed_content": processed_content,
            "compliance_result": compliance_result,
            "timestamp": time.time()
        }

    def check_investment_advice(self, advice: Dict) -> Dict:
        """检查投资建议"""
        issues = []

        # 检查建议内容
        if "content" in advice:
            content_issues = self._check_forbidden_words(advice["content"])
            issues.extend(content_issues)

        # 检查信息来源
        if "source" in advice:
            source_issues = self._check_source(advice["source"])
            issues.extend(source_issues)
        else:
            issues.append("缺少信息来源")

        # 检查风险提示
        if "content" in advice:
            risk_issues = self._check_risk_warning(advice["content"])
            issues.extend(risk_issues)

        # 检查建议类型
        if "type" in advice:
            advice_type = advice["type"]
            if advice_type not in ["buy", "sell", "hold", "neutral"]:
                issues.append(f"无效的建议类型: {advice_type}")

        # 生成合规报告
        is_compliant = len(issues) == 0

        return {
            "is_compliant": is_compliant,
            "issues": issues,
            "advice": advice,
            "timestamp": time.time()
        }

    def get_authoritative_sources(self) -> List[str]:
        """获取权威信息来源列表"""
        return self.authoritative_sources

    def get_forbidden_words(self) -> List[str]:
        """获取禁止词汇列表"""
        return self.forbidden_words

# 测试代码
if __name__ == "__main__":
    agent = ComplianceAgent()

    # 测试合规检查
    test_content = "易方达蓝筹精选基金必涨,保本保收益,无风险投资"
    source = "东方财富网"

    result = agent.check_compliance(test_content, source)
    print("合规检查结果:")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    # 测试生成合规内容
    compliant_content = agent.generate_compliant_content(test_content, source)
    print("\n生成合规内容:")
    print(compliant_content["processed_content"])

    # 测试投资建议检查
    investment_advice = {
        "type": "buy",
        "content": "建议买入易方达蓝筹精选基金,必定上涨",
        "source": "雪球",
        "target": "005827",
        "reason": "业绩表现优异"
    }

    advice_result = agent.check_investment_advice(investment_advice)
    print("\n投资建议检查结果:")
    print(json.dumps(advice_result, ensure_ascii=False, indent=2))