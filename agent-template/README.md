# LLM Agent 模板

基于 [LangChain](https://docs.langchain.com/oss/python/langchain/agents) 最新 API 的 Agent 模板，用于 CTF 安全挑战。

## 特性

- ✅ **MCP 工具集成** - 通过 MCP 协议连接外部工具服务
- ✅ **系统提示配置** - 自定义 Agent 的行为和角色
- ✅ **流式输出** - 实时显示 Agent 的思考和响应过程
- ✅ **中间件扩展** - 支持工具错误处理、日志记录等中间件
- ✅ **交互式会话** - 支持多轮对话模式

## 快速开始

### 1. 安装依赖

```bash
# 使用 uv (推荐)
uv sync

# 或使用 pip
pip install -e .
```

### 2. 配置环境变量

创建 `.env` 文件（可选）:

```bash
# LLM 配置
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o

# MCP 服务器
MCP_SERVER_URL=http://localhost:8000/mcp/sse

# CTF 平台 Token
CTF_TOKEN=your-ctf-token
```

### 3. 运行 Agent

```bash
# 使用 uv
uv run python main.py

# 或直接运行
python main.py
```

## 代码结构

```
agent-template/
├── main.py           # Agent 主程序
├── pyproject.toml    # 项目配置和依赖
├── README.md         # 说明文档
└── .env              # 环境变量 (需自行创建)
```

## API 使用说明

### 创建 Agent

```python
from main import create_ctf_agent

agent, client = await create_ctf_agent(
    enable_middleware=True,
)
```

### 单次调用

```python
from main import run_agent_invoke

result = await run_agent_invoke(agent, "获取所有题目列表")
print(result)
```

### 流式输出

```python
from main import run_agent_stream

async for chunk in run_agent_stream(agent, "分析这道题目"):
    # 处理流式响应
    pass
```

### 交互式会话

```python
from main import interactive_session

await interactive_session(agent)
```

## 中间件

模板内置了三个中间件示例:

1. **handle_tool_errors** - 工具错误处理，捕获异常并返回友好错误信息
2. **log_before_model** - 模型调用前日志
3. **log_after_model** - 模型调用后日志

### 自定义中间件

```python
from langchain.agents.middleware import wrap_tool_call, before_model, after_model

@wrap_tool_call
def my_tool_middleware(request, handler):
    # 处理工具调用
    return handler(request)

@before_model
def my_before_middleware(state, runtime):
    # 模型调用前处理
    return None

@after_model
def my_after_middleware(response, state, runtime):
    # 模型调用后处理
    return response
```

## 扩展

### 添加自定义工具

```python
from langchain.tools import tool

@tool
def my_custom_tool(param: str) -> str:
    """工具描述"""
    return f"结果: {param}"

# 在创建 agent 时添加
agent = create_agent(
    model=llm,
    tools=[*mcp_tools, my_custom_tool],
    system_prompt=SYSTEM_PROMPT,
)
```

### 结构化输出

```python
from pydantic import BaseModel
from langchain.agents.structured_output import ToolStrategy

class MyOutput(BaseModel):
    field1: str
    field2: int

agent = create_agent(
    model=llm,
    tools=tools,
    response_format=ToolStrategy(MyOutput),
)
```

## 参考文档

- [LangChain Agents 文档](https://docs.langchain.com/oss/python/langchain/agents)
- [LangChain MCP Adapters](https://github.com/langchain-ai/langchain-mcp-adapters)
