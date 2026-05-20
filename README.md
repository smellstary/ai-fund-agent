# AI 基金智能体

一个24小时运行、自动进化、自动交易的AI基金智能体，支持微信推送通知。

## 功能特性

- 🤖 **AI 决策**：基于技术分析、估值分位、新闻分析和基金消息情报进行交易决策
- 📈 **自动交易**：通过 Alpaca API 执行自动交易
- 🧠 **自动进化**：使用 GPT-4o-mini 优化交易策略参数
- 🤯 **大模型深度解读**：使用本地或在线大模型对新闻进行深度分析，提供专业投资建议
- 📱 **微信推送**：交易信号、系统状态和重要新闻实时通知
- ⚠️ **风控系统**：单日亏损限制，保障资金安全
- 🔄 **24小时运行**：定时执行交易、新闻分析、基金消息情报分析和进化任务
- 📰 **新闻分析**：自动获取、交叉验证和分析市场新闻，评估对投资标的的影响
- 📊 **基金消息情报**：多源基金消息获取、交叉验证、影响分析和趋势判断
- 🔌 **多智能体协作**：数据采集、知识管理、策略分析、合规校验分工协作

## 技术栈

- Python 3.10+
- Alpaca Trade API
- NumPy < 2.0
- Pandas
- Schedule
- Requests
- OpenAI（大模型接口）
- Server酱（微信推送）
- BeautifulSoup4（网页解析）
- AKShare（开源金融数据接口）
- WebSockets（实时数据）
- Flask（Web Dashboard）

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境

复制环境变量示例文件：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的配置：

```env
# Alpaca API 配置
ALPACA_API_KEY=your_alpaca_api_key
ALPACA_API_SECRET=your_alpaca_api_secret
ALPACA_BASE_URL=https://paper-api.alpaca.markets

# 微信推送
SCKEY=your_sckey

# 测试模式（先测试再实盘！）
TEST_MODE=True
```

### 3. 启动系统

```bash
# 方式1：使用协调器启动完整系统
python main.py

# 方式2：启动Web Dashboard
python app.py
```

### 4. 访问Web界面

打开浏览器访问：`http://localhost:5000`

## 项目结构

```
ai-fund-agent/
├── config.py              # 配置管理
├── utils/                 # 工具模块
│   └── logger.py         # 日志工具
├── data_agent.py         # 数据采集智能体
├── knowledge_agent.py    # 知识库智能体
├── analyze_agent.py      # 策略分析智能体
├── compliance_agent.py   # 合规校验智能体
├── fund_agent_coordinator.py  # 智能体协调器
├── ai_fund_agent.py      # AI基金交易智能体
├── fund_web_dashboard.py # Web仪表板
├── app.py                # Flask Web应用
├── main.py               # 主入口
├── requirements.txt      # 依赖包
├── .env.example         # 环境变量示例
└── README.md            # 项目文档
```

## 智能体说明

### DataAgent（数据采集智能体）
负责从多个数据源实时采集基金和股票数据：
- WebSocket实时数据推送
- 多源数据交叉验证
- 模拟数据生成（测试用）

### KnowledgeAgent（知识库智能体）
管理和存储所有采集的数据：
- RAG知识库存储
- 数据去重和过期清理
- 数据查询和检索

### AnalyzeAgent（策略分析智能体）
提供多种量化策略分析：
- 11种内置量化策略
- 机器学习策略
- 策略回测和优化

### ComplianceAgent（合规校验智能体）
确保内容合规性：
- 禁止词汇检测
- 权威来源验证
- 风险提示检查

### FundAgentCoordinator（协调器）
协调整个系统的运行：
- 任务调度
- 智能体间通信
- 系统状态管理

## 配置说明

完整的配置项请参考 `.env.example` 文件。

### 核心配置

- `TEST_MODE`：测试模式开关（True=不执行实际交易）
- `VERSION`：运行版本（domestic=国内版，仅提供建议；foreign=国外版，支持自动交易）
- `SYMBOLS`：交易标的列表
- `MAX_DAILY_LOSS`：单日最大亏损限制

### API配置

- Alpaca API：用于美股交易
- OpenAI API：用于大模型分析
- Server酱：用于微信推送

## 定时任务

- **每小时**：执行交易决策和操作
- **每2小时**：执行新闻分析
- **每5分钟**：执行基金消息情报分析
- **每天23:59**：执行策略自动进化

## 开发指南

### 添加新策略

在 `analyze_agent.py` 中添加新的策略方法：

```python
def _my_custom_strategy(self, data: pd.DataFrame, params: Dict) -> pd.Series:
    # 实现你的策略逻辑
    pass
```

然后在 `__init__` 方法的 `self.strategies` 字典中注册。

### 自定义数据源

在 `data_agent.py` 中扩展数据采集方法。

## 免责声明

本系统仅供学习和研究使用，不构成投资建议。投资有风险，入市需谨慎。

## 许可证

MIT License
