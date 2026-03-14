#!/usr/bin/env python3
"""
MCP 接口调试脚本 - 使用官方 MCP SDK

使用方法:
1. 安装依赖: pip install mcp httpx
2. 确保后端运行中 (本地开发或 docker-compose)
3. 运行: python scripts/test_mcp.py

MCP 服务端点: http://localhost:8000/mcp (SSE transport)

可用的 MCP 工具:
- list_challenges: 获取题目列表
- get_challenge_detail: 获取题目详情
- start_challenge: 启动靶场
- stop_challenge: 停止靶场
- submit_flag: 提交 flag
- get_status: 获取当前状态
"""

import asyncio
import json
import os
import sys

# Check dependencies
try:
    from mcp import ClientSession
    from mcp.client.sse import sse_client
except ImportError:
    print("请安装 MCP SDK: pip install mcp")
    sys.exit(1)

try:
    import httpx
except ImportError:
    print("请安装 httpx: pip install httpx")
    sys.exit(1)


# Configuration
MCP_URL = os.getenv("MCP_URL", "http://localhost:8000/mcp")
TEAM_TOKEN = os.getenv("TEAM_TOKEN", "")


async def test_mcp_connection():
    """Test MCP server connection and list available tools."""
    print(f"连接到 MCP 服务器: {MCP_URL}")
    print("=" * 50)
    
    async with sse_client(MCP_URL) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            # Initialize the session
            await session.initialize()
            print("✅ MCP 会话初始化成功!")
            
            # List available tools
            tools = await session.list_tools()
            print(f"\n📋 可用工具 ({len(tools.tools)}):")
            for tool in tools.tools:
                print(f"  - {tool.name}: {tool.description}")
            
            return session, tools


async def call_tool(session: ClientSession, tool_name: str, arguments: dict):
    """Call an MCP tool and return the result."""
    print(f"\n📤 调用工具: {tool_name}")
    print(f"   参数: {json.dumps(arguments, ensure_ascii=False)}")
    
    result = await session.call_tool(tool_name, arguments)
    
    print("📥 结果:")
    for content in result.content:
        if hasattr(content, 'text'):
            try:
                parsed = json.loads(content.text)
                print(json.dumps(parsed, indent=2, ensure_ascii=False))
            except json.JSONDecodeError:
                print(content.text)
    
    return result


async def interactive_mode(token: str):
    """交互式模式"""
    print("\n" + "=" * 50)
    print("MCP 交互式调试 (使用官方 MCP SDK)")
    print("=" * 50)
    print("可用命令:")
    print("  tools           - 列出所有工具")
    print("  list            - 列出题目")
    print("  detail <id>     - 题目详情")
    print("  start <id>      - 启动靶场")
    print("  stop <id>       - 停止靶场")
    print("  submit <id> <flag> - 提交 flag")
    print("  status          - 当前状态")
    print("  quit / exit     - 退出")
    print("=" * 50)
    
    async with sse_client(MCP_URL) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            print("✅ MCP 会话已建立\n")
            
            while True:
                try:
                    cmd = input("> ").strip()
                    if not cmd:
                        continue
                    
                    parts = cmd.split()
                    action = parts[0].lower()
                    
                    if action in ("quit", "exit", "q"):
                        break
                    elif action == "tools":
                        tools = await session.list_tools()
                        print(f"\n📋 可用工具 ({len(tools.tools)}):")
                        for tool in tools.tools:
                            print(f"  - {tool.name}")
                            print(f"    {tool.description}")
                            if tool.inputSchema:
                                props = tool.inputSchema.get("properties", {})
                                required = tool.inputSchema.get("required", [])
                                for prop_name, prop_info in props.items():
                                    req = "*" if prop_name in required else ""
                                    desc = prop_info.get("description", "")
                                    print(f"      {prop_name}{req}: {desc}")
                    elif action == "list":
                        await call_tool(session, "list_challenges", {"token": token})
                    elif action == "detail":
                        if len(parts) < 2:
                            print("用法: detail <challenge_id>")
                            continue
                        await call_tool(session, "get_challenge_detail", {
                            "token": token, 
                            "challenge_id": parts[1]
                        })
                    elif action == "start":
                        if len(parts) < 2:
                            print("用法: start <challenge_id>")
                            continue
                        await call_tool(session, "start_challenge", {
                            "token": token, 
                            "challenge_id": parts[1]
                        })
                    elif action == "stop":
                        if len(parts) < 2:
                            print("用法: stop <challenge_id>")
                            continue
                        await call_tool(session, "stop_challenge", {
                            "token": token, 
                            "challenge_id": parts[1]
                        })
                    elif action == "submit":
                        if len(parts) < 3:
                            print("用法: submit <challenge_id> <flag>")
                            continue
                        await call_tool(session, "submit_flag", {
                            "token": token, 
                            "challenge_id": parts[1], 
                            "flag": parts[2]
                        })
                    elif action == "status":
                        await call_tool(session, "get_status", {"token": token})
                    else:
                        print(f"未知命令: {action}")
                        
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    print(f"错误: {e}")


async def demo_mode(token: str):
    """演示模式 - 自动执行一系列测试"""
    print("\n=== 演示模式 ===\n")
    
    async with sse_client(MCP_URL) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            print("✅ MCP 会话已建立\n")
            
            # 1. 列出工具
            tools = await session.list_tools()
            print(f"📋 发现 {len(tools.tools)} 个工具")
            
            # 2. 获取状态
            await call_tool(session, "get_status", {"token": token})
            
            # 3. 列出题目
            await call_tool(session, "list_challenges", {"token": token})


async def simple_test():
    """简单测试 - 只测试连接"""
    print(f"测试连接到: {MCP_URL}")
    
    # First check if server is running
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{MCP_URL}/info")
            if response.status_code == 404:
                # Try the main server
                response = await client.get("http://localhost:8000/mcp/info")
            print(f"服务器信息: {response.json()}")
        except Exception as e:
            print(f"无法连接服务器: {e}")
            return
    
    try:
        async with sse_client(MCP_URL) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("✅ MCP 连接成功!")
                
                tools = await session.list_tools()
                print(f"📋 可用工具: {[t.name for t in tools.tools]}")
    except Exception as e:
        print(f"❌ 连接失败: {e}")


async def main():
    # Check token
    token = TEAM_TOKEN
    if not token:
        print("=" * 50)
        print("MCP 调试工具 (使用官方 MCP Python SDK)")
        print("=" * 50)
        print(f"\nMCP 服务端点: {MCP_URL}")
        print("\n选择模式:")
        print("  1. 简单测试 (测试连接)")
        print("  2. 交互式模式 (需要 Token)")
        print("  3. 演示模式 (需要 Token)")
        
        choice = input("\n选择 (1/2/3, 默认1): ").strip() or "1"
        
        if choice == "1":
            await simple_test()
            return
        
        print("\n请输入你的 Team API Token (可在前端 Agent & Token 页面获取):")
        token = input("> ").strip()
        if not token:
            print("Token 不能为空!")
            return
        
        if choice == "3":
            await demo_mode(token)
        else:
            await interactive_mode(token)
    else:
        await interactive_mode(token)


if __name__ == "__main__":
    asyncio.run(main())
