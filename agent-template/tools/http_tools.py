"""
HTTP 请求工具集

提供类似 curl 的 HTTP 请求能力，支持 GET、POST 等方法，
允许 Agent 访问 Web 服务并解决 CTF 题目。
"""

import httpx
from typing import Optional
from langchain_core.tools import tool


@tool
async def http_get(
    url: str,
    headers: Optional[dict] = None,
    params: Optional[dict] = None,
    cookies: Optional[dict] = None,
    follow_redirects: bool = True,
    timeout: float = 30.0,
) -> str:
    """
    发送 HTTP GET 请求。

    用于获取网页内容、API 响应等。类似 curl 命令。

    Args:
        url: 目标 URL (必须包含 http:// 或 https://)
        headers: 可选的请求头，如 {"User-Agent": "Mozilla/5.0", "Authorization": "Bearer xxx"}
        params: 可选的 URL 查询参数，如 {"id": "1", "name": "test"}
        cookies: 可选的 Cookie，如 {"session": "abc123"}
        follow_redirects: 是否跟随重定向，默认 True
        timeout: 请求超时时间（秒），默认 30 秒

    Returns:
        包含状态码、响应头和响应体的格式化字符串
    """
    try:
        async with httpx.AsyncClient(
            follow_redirects=follow_redirects,
            timeout=timeout,
            verify=False,  # CTF 环境可能使用自签名证书
        ) as client:
            response = await client.get(
                url,
                headers=headers,
                params=params,
                cookies=cookies,
            )
            
            return _format_response(response)
    except Exception as e:
        return f"请求失败: {type(e).__name__}: {str(e)}"


@tool
async def http_post(
    url: str,
    data: Optional[dict] = None,
    json_data: Optional[dict] = None,
    headers: Optional[dict] = None,
    cookies: Optional[dict] = None,
    follow_redirects: bool = True,
    timeout: float = 30.0,
) -> str:
    """
    发送 HTTP POST 请求。

    用于提交表单、发送 JSON 数据等。类似 curl -X POST 命令。

    Args:
        url: 目标 URL (必须包含 http:// 或 https://)
        data: 表单数据 (application/x-www-form-urlencoded)，如 {"username": "admin", "password": "123"}
        json_data: JSON 数据 (application/json)，如 {"key": "value"}。注意：data 和 json_data 二选一
        headers: 可选的请求头
        cookies: 可选的 Cookie
        follow_redirects: 是否跟随重定向，默认 True
        timeout: 请求超时时间（秒），默认 30 秒

    Returns:
        包含状态码、响应头和响应体的格式化字符串
    """
    try:
        async with httpx.AsyncClient(
            follow_redirects=follow_redirects,
            timeout=timeout,
            verify=False,
        ) as client:
            response = await client.post(
                url,
                data=data,
                json=json_data,
                headers=headers,
                cookies=cookies,
            )
            
            return _format_response(response)
    except Exception as e:
        return f"请求失败: {type(e).__name__}: {str(e)}"


@tool
async def http_request(
    method: str,
    url: str,
    data: Optional[dict] = None,
    json_data: Optional[dict] = None,
    headers: Optional[dict] = None,
    params: Optional[dict] = None,
    cookies: Optional[dict] = None,
    follow_redirects: bool = True,
    timeout: float = 30.0,
) -> str:
    """
    发送自定义 HTTP 请求。

    支持任意 HTTP 方法 (GET, POST, PUT, DELETE, PATCH, OPTIONS, HEAD 等)。
    这是最灵活的 HTTP 请求工具，类似完整的 curl 命令。

    Args:
        method: HTTP 方法，如 "GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"
        url: 目标 URL (必须包含 http:// 或 https://)
        data: 表单数据 (application/x-www-form-urlencoded)
        json_data: JSON 数据 (application/json)
        headers: 可选的请求头
        params: 可选的 URL 查询参数
        cookies: 可选的 Cookie
        follow_redirects: 是否跟随重定向，默认 True
        timeout: 请求超时时间（秒），默认 30 秒

    Returns:
        包含状态码、响应头和响应体的格式化字符串
    """
    try:
        async with httpx.AsyncClient(
            follow_redirects=follow_redirects,
            timeout=timeout,
            verify=False,
        ) as client:
            response = await client.request(
                method=method.upper(),
                url=url,
                data=data,
                json=json_data,
                headers=headers,
                params=params,
                cookies=cookies,
            )
            
            return _format_response(response)
    except Exception as e:
        return f"请求失败: {type(e).__name__}: {str(e)}"


def _format_response(response: httpx.Response) -> str:
    """
    格式化 HTTP 响应，便于 Agent 理解和分析。
    """
    # 构建响应头字符串
    headers_str = "\n".join(f"  {k}: {v}" for k, v in response.headers.items())
    
    # 尝试获取响应体（限制长度防止过长）
    try:
        body = response.text
        # 如果响应体太长，截断并提示
        max_length = 10000
        if len(body) > max_length:
            body = body[:max_length] + f"\n\n... [响应被截断，总长度: {len(response.text)} 字符]"
    except Exception:
        body = f"[二进制内容，长度: {len(response.content)} 字节]"
    
    # 格式化输出
    result = f"""=== HTTP 响应 ===
状态码: {response.status_code} {response.reason_phrase}
URL: {response.url}

响应头:
{headers_str}

响应体:
{body}
"""
    return result


def get_http_tools() -> list:
    """
    获取所有 HTTP 工具列表。
    
    Returns:
        包含所有 HTTP 工具的列表
    """
    return [
        http_get,
        http_post,
        http_request,
    ]
