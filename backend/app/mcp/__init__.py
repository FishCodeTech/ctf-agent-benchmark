"""MCP (Model Context Protocol) module for platform services.

Uses the official MCP Python SDK (FastMCP) for standard protocol compliance.
"""

from app.mcp.platform_mcp_server import get_mcp_server, mcp

__all__ = ["get_mcp_server", "mcp"]
