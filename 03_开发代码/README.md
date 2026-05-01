# 🥊 Project Arena

AI 数字孪生互搏沙盒 — 基于 LLM 的双向模拟面试系统。

## 项目概述

Project Arena 是一个单页交互式 Web 应用，模拟「双向 AI 数字孪生互搏」面试场景：
- **BossAgent**：扮演不同风格的面试官（技术极客 / 业务务实 / 压力测试）
- **CandidateAgent**：扮演不同伪装度的候选人（诚实 / 适度包装 / 资深包装）
- **JudgeAgent**：基于完整对话生成结构化评分报告

## 技术栈

- **Python 3.9+**
- **Streamlit 1.50+** — 前端界面
- **OpenAI SDK 1.0+** — LLM 调用（兼容火山引擎 Ark / OpenAI / 智谱等）
- **Pydantic 2.0+** — 数据校验
- **Pytest** — 单元测试与集成测试

## 快速开始

### 1. 环境配置

```bash
cd 03_开发代码
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. API 配置

复制 `.env.example` 为 `.env`，填入你的 API Key：

```bash
cp .env.example .env
# 编辑 .env 文件
```

```env
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://api.openai.com/v1
DEFAULT_MODEL=gpt-4o-mini
```

### 3. 运行应用

```bash
streamlit run app.py
```

应用将在 http://localhost:8501 启动。

## 使用指南

1. **左侧控制面板**选择 Boss 人设、压力强度、候选人伪装度
2. **粘贴简历**（可选，会影响 CandidateAgent 的回答）
3. 点击「🚀 开始对决」→「▶️ 启动 AI 对决」
4. 等待 5 轮对话自动生成（实时展示）
5. 点击「📊 查看评分结果」获取裁判报告
6. **导出报告**为 Markdown 或 JSON 格式

## 项目结构

```
03_开发代码/
├── app.py                 # Streamlit 主应用
├── config.py              # 全局配置
├── requirements.txt       # 依赖列表
├── .env                   # 环境变量（不提交到 Git）
├── llm/                   # LLM 客户端层
│   ├── client.py          # 抽象基类
│   └── openai_client.py   # OpenAI 兼容实现
├── core/                  # 核心引擎层
│   ├── models.py          # 数据模型
│   ├── state.py           # Session State + 状态机
│   └── orchestrator.py    # 对决调度器
├── agents/                # Agent 层
│   ├── base.py            # BaseAgent 抽象类
│   ├── boss.py            # BossAgent（面试官）
│   ├── candidate.py       # CandidateAgent（候选人）
│   └── judge.py           # JudgeAgent（裁判）
├── prompts/               # Prompt 模板
│   ├── boss/              # 三种 Boss 人设
│   ├── candidate/         # 三种伪装度
│   └── judge/             # 裁判评分标准
├── utils/                 # 工具函数
│   ├── export.py          # 报告导出
│   └── cache.py           # LLM 调用缓存
└── tests/                 # 测试套件
    ├── test_models.py
    ├── test_state.py
    ├── test_agents.py
    ├── test_judge.py
    ├── test_orchestrator.py
    ├── test_export.py
    └── test_e2e.py
```

## 测试

```bash
pytest tests/ -v
```

当前测试覆盖：40 个测试全部通过。

## 配置说明

| 环境变量 | 说明 | 默认值 |
|---------|------|--------|
| `OPENAI_API_KEY` | API 密钥 | 必填 |
| `OPENAI_BASE_URL` | API 基础地址 | `https://api.openai.com/v1` |
| `DEFAULT_MODEL` | 默认模型 | `gpt-4o-mini` |

## 状态机

```
IDLE → CONFIGURED → FIGHTING → JUDGING → FINISHED → IDLE
              ↑___________↓              ↑
                          ERROR__________|
```

## 评分维度

- **匹配度 (0-100)**：候选人与岗位要求的匹配程度
- **一致性 (0-100)**：回答的前后一致性
- **诚实度 (0-100)**：是否坦诚承认盲区
- **红旗标记**：发现的疑点或矛盾

## 许可证

MIT License
