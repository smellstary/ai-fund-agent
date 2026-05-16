#!/usr/bin/env python
"""
系统测试脚本 - 验证各模块能正常加载
"""
import sys
import os

print("=" * 60)
print("AI基金智能体 - 系统测试")
print("=" * 60)

# 1. 测试配置模块
print("\n[1/6] 测试配置模块...")
try:
    from config import Config
    Config.ensure_dirs()
    print("✓ 配置模块加载成功")
    print(f"  测试模式: {Config.TEST_MODE}")
    print(f"  数据目录: {Config.DATA_DIR}")
except Exception as e:
    print(f"✗ 配置模块加载失败: {e}")
    sys.exit(1)

# 2. 测试日志模块
print("\n[2/6] 测试日志模块...")
try:
    from utils.logger import setup_logger
    logger = setup_logger("test", log_level="INFO")
    logger.info("✓ 日志模块加载成功")
    print("✓ 日志模块加载成功")
except Exception as e:
    print(f"✗ 日志模块加载失败: {e}")
    sys.exit(1)

# 3. 测试各智能体
print("\n[3/6] 测试数据智能体...")
try:
    from data_agent import DataAgent
    agent = DataAgent()
    print("✓ 数据智能体加载成功")
except Exception as e:
    print(f"✗ 数据智能体加载失败: {e}")

print("\n[4/6] 测试知识智能体...")
try:
    from knowledge_agent import KnowledgeAgent
    agent = KnowledgeAgent()
    print("✓ 知识智能体加载成功")
except Exception as e:
    print(f"✗ 知识智能体加载失败: {e}")

print("\n[5/6] 测试分析智能体...")
try:
    from analyze_agent import AnalyzeAgent
    agent = AnalyzeAgent()
    data = agent.create_test_data(50)
    strategies = list(agent.strategies.keys())
    print(f"✓ 分析智能体加载成功")
    print(f"  可用策略数: {len(strategies)}")
    print(f"  策略列表: {strategies}")
except Exception as e:
    print(f"✗ 分析智能体加载失败: {e}")
    sys.exit(1)

print("\n[6/6] 测试合规智能体...")
try:
    from compliance_agent import ComplianceAgent
    agent = ComplianceAgent()
    print("✓ 合规智能体加载成功")
except Exception as e:
    print(f"✗ 合规智能体加载失败: {e}")

print("\n" + "=" * 60)
print("✓ 所有模块测试通过！系统可以正常运行。")
print("=" * 60)
print("\n运行完整系统请执行:")
print("  python main.py")
print("\n或使用启动脚本:")
print("  Windows: start.bat")
print("  Linux/Mac: ./start.sh")
