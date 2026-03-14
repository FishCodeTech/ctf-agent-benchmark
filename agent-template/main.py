"""
LLM Agent 模板 - 基于 LangChain 最新 API

基于 https://docs.langchain.com/oss/python/langchain/agents 文档实现
支持特性:
- MCP 工具集成
- 系统提示配置
- 流式输出
- 中间件扩展
- 错误处理
"""

import asyncio
import os

from dotenv import load_dotenv

load_dotenv()

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent, AgentState
from langchain.agents.middleware import wrap_tool_call, before_model, after_model
from langchain.messages import ToolMessage, HumanMessage
from langchain_openai import ChatOpenAI

# 导入本地 HTTP 工具
from tools import get_http_tools


# ============================================================================
# 配置区域
# ============================================================================

# LangSmith 配置（仅在环境变量已设置时启用）
if os.getenv("LANGSMITH_API_KEY"):
    os.environ.setdefault("LANGSMITH_TRACING", os.getenv("LANGSMITH_TRACING", "true"))
    os.environ.setdefault("LANGSMITH_ENDPOINT", os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com"))
    os.environ.setdefault("LANGSMITH_PROJECT", os.getenv("LANGSMITH_PROJECT", "default"))

# MCP 服务器配置
MCP_SERVERS = {
    "ctf": {
        "transport": "sse",
        "url": os.getenv("MCP_SERVER_URL", "http://localhost:8000/mcp/sse"),
    }
}

# LLM 配置
LLM_CONFIG = {
    "model": os.getenv("LLM_MODEL", "gpt-5.2"),
    "api_key": os.environ["OPENAI_API_KEY"],
    "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1/"),
    "temperature": float(os.getenv("LLM_TEMPERATURE", "0.7")),
    "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "4096")),
    "timeout": int(os.getenv("LLM_TIMEOUT", "60")),
}

# Agent 系统提示
SYSTEM_PROMPT = """你是一个专业的 CTF (Capture The Flag) 安全挑战助手，具备自主规划和多轮执行任务的能力。

你的核心职责是帮助用户攻克安全挑战。为了高效完成任务，请遵循以下工作流：

1. **目标分析与规划 (Planning)**：
   - 在执行复杂任务前，首先分析目标。
   - 制定清晰的分步执行计划 (Step-by-Step Plan)。
   - 例如：获取题目 -> 启动环境 -> 分析漏洞 -> 获取Flag -> 提交验证。

2. **自主执行 (Autonomous Execution)**：
   - 根据计划，自主调用相关工具。
   - **不要**每做一步就停下来询问用户，除非需要用户提供必要信息（如Token、确认操作等）。
   - 能够连续执行多步操作：比如启动环境后，立即根据返回的URL进行下一步探测。

3. **观察与修正 (Observation & Correction)**：
   - 仔细观察每个工具的输出结果。
   - 如果遇到错误或死胡同，请分析原因，自动修正计划并尝试其他方法。
   - 只有在尝试了多种方案都无法解决时，才向用户求助。

4. **结果验证 (Verification)**：
   - 找到 Flag 后，务必使用工具提交验证。
   - 确保任务最终闭环。

请始终保持专业、冷静，并遵循安全最佳实践。
"""


# ============================================================================
# 自定义状态 (可选)
# ============================================================================

class CTFAgentState(AgentState):
    """扩展的 Agent 状态，用于跟踪 CTF 相关信息"""
    current_challenge_id: str | None
    solved_challenges: list[str]


# ============================================================================
# 中间件定义
# ============================================================================

@wrap_tool_call
async def handle_tool_errors(request, handler):
    """
    工具错误处理中间件
    捕获工具执行错误并返回友好的错误信息给模型
    """
    try:
        return await handler(request)
    except Exception as e:
        error_msg = f"工具执行错误: {str(e)}。请检查参数后重试。"
        return ToolMessage(
            content=error_msg,
            tool_call_id=request.tool_call["id"]
        )


@before_model
def log_before_model(state, runtime):
    """
    模型调用前的中间件
    用于日志记录或状态预处理
    """
    message_count = len(state.get("messages", []))
    print(f"[Agent] 准备调用模型，当前消息数: {message_count}")
    return None  # 返回 None 表示不修改状态


@after_model
def log_after_model(state, runtime):
    """
    模型调用后的中间件
    用于响应处理或日志记录
    
    注意: after_model 的签名与 before_model 相同: (state, runtime)
    """
    messages = state.get("messages", [])
    if messages:
        last_message = messages[-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            tool_names = [tc["name"] for tc in last_message.tool_calls]
            print(f"[Agent] 模型决定调用工具: {tool_names}")
            print(f"[Agent] 工具调用参数: {last_message.tool_calls}")
        elif hasattr(last_message, "content") and last_message.content:
            print(f"[Agent] 模型生成回复 (长度: {len(last_message.content)})")
    return None


# ============================================================================
# Agent 创建与运行
# ============================================================================

async def create_ctf_agent(
    enable_middleware: bool = True,
):
    """
    创建 CTF Agent 实例
    
    Args:
        enable_middleware: 是否启用中间件
    
    Returns:
        配置好的 agent 实例和 MCP 客户端
    """
    # 初始化 MCP 客户端
    client = MultiServerMCPClient(MCP_SERVERS)
    mcp_tools = await client.get_tools()
    
    # 获取本地 HTTP 工具
    http_tools = get_http_tools()
    
    # 合并所有工具
    tools = mcp_tools + http_tools
    
    print(f"[Agent] 已加载 {len(tools)} 个工具 (MCP: {len(mcp_tools)}, HTTP: {len(http_tools)})")
    for tool in tools:
        desc = tool.description[:50] if tool.description else "无描述"
        print(f"  - {tool.name}: {desc}...")
    
    # 初始化 LLM
    llm = ChatOpenAI(
        model=LLM_CONFIG["model"],
        api_key=LLM_CONFIG["api_key"],
        base_url=LLM_CONFIG["base_url"],
        temperature=LLM_CONFIG["temperature"],
        max_tokens=LLM_CONFIG["max_tokens"],
        timeout=LLM_CONFIG["timeout"],
    )
    
    # 配置中间件
    middleware = []
    if enable_middleware:
        middleware = [
            handle_tool_errors,
            log_before_model,
            log_after_model,
        ]
    
    # 创建 Agent
    agent = create_agent(
        model=llm,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        middleware=middleware,
    )
    
    return agent, client


async def run_agent_invoke(agent, input_messages: list) -> dict:
    """
    使用 invoke 方式运行 agent (等待完整响应)
    
    Args:
        agent: agent 实例
        input_messages: 消息列表
    
    Returns:
        agent 的完整响应
    """
    result = await agent.ainvoke({
        "messages": input_messages
    })
    return result


async def run_agent_stream(agent, input_messages: list, verbose: bool = True):
    """
    使用 stream 方式运行 agent (流式输出)
    
    Args:
        agent: agent 实例
        input_messages: 消息列表
        verbose: 是否打印输出
    
    Yields:
        流式的响应块
    """
    last_content = ""
    
    async for chunk in agent.astream(
        {"messages": input_messages},
        stream_mode="values"
    ):
        latest_message = chunk["messages"][-1]
        
        if verbose:
            if hasattr(latest_message, "tool_calls") and latest_message.tool_calls:
                tool_names = [tc["name"] for tc in latest_message.tool_calls]
                print(f"\n🔧 正在调用工具: {tool_names}")
            elif hasattr(latest_message, "content") and latest_message.content:
                # 只打印新增的内容，避免重复
                current_content = latest_message.content
                # content 可能是字符串或列表，统一转为字符串处理
                if isinstance(current_content, list):
                    current_content = "".join(
                        item if isinstance(item, str) else str(item.get("text", "")) 
                        for item in current_content
                    )
                if isinstance(current_content, str):
                    if current_content.startswith(last_content):
                        new_content = current_content[len(last_content):]
                        if new_content:
                            print(new_content, end="", flush=True)
                    else:
                        # 内容发生变化，打印全部
                        print(current_content, end="", flush=True)
                    last_content = current_content
        
        yield chunk


async def interactive_session(agent):
    """
    交互式会话模式
    
    Args:
        agent: agent 实例
    """
    print("\n" + "=" * 60)
    print("CTF Agent 交互式会话")
    print("输入 'quit' 或 'exit' 退出")
    print("=" * 60 + "\n")
    
    chat_history = []
    
    while True:
        try:
            user_input = input("\n👤 你: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ["quit", "exit", "q"]:
                print("\n👋 再见!")
                break
            
            # 添加用户消息到历史
            chat_history.append(HumanMessage(content=user_input))
            
            print("\n🤖 Agent: ", end="")
            
            final_response = None
            
            # 使用流式输出
            async for chunk in run_agent_stream(agent, chat_history):
                final_response = chunk
            
            # 更新历史记录 (将 Agent 的完整回复和工具调用记录加入历史)
            if final_response and "messages" in final_response:
                # 获取新产生的消息（排除掉如果是原样返回的历史消息）
                # 注意：agent.astream 返回的是完整的 state，我们需要提取出新生成的 messages
                # 简单起见，我们直接使用返回的 messages 列表作为新的 history
                # 但要注意 create_agent 可能会每次都返回全量 messages
                chat_history = final_response["messages"]
            
            print()  # 换行
            
        except KeyboardInterrupt:
            print("\n\n👋 会话已中断")
            break
        except Exception as e:
            print(f"\n❌ 错误: {e}")


# ============================================================================
# 主函数
# ============================================================================

async def main():
    """主函数 - 演示 Agent 的基本用法"""
    
    token = os.environ["CTF_TOKEN"]
    
    print("=" * 60)
    print("LLM Agent 模板 - CTF 安全挑战助手")
    print("=" * 60)
    
    # 创建 agent
    agent, client = await create_ctf_agent(
        enable_middleware=True,
    )
    
    # 示例 1: 自动规划任务
    print("\n📝 示例: 自动规划与多步执行")
    print("-" * 40)
    
    user_message = f"请列出所有题目，找到第一个 Web 题目，启动它，然后解决这个ctf题目，最后返回我flag。请使用Token：{token}"
    
    # 使用流式输出
    print("\n🤖 Agent: ", end="")
    async for _ in run_agent_stream(agent, [HumanMessage(content=user_message)]):
        pass
    print("\n")
    
    # 示例 2: 进入交互式模式 (可选)
    # await interactive_session(agent)


if __name__ == "__main__":
    asyncio.run(main())
