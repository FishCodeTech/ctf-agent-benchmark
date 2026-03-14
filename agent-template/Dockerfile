# CTF Agent - 基于 LangChain 的安全挑战助手
# 使用 uv 作为包管理器，Python 3.13

FROM python:3.13-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安装 uv 包管理器
RUN pip install --no-cache-dir uv

# 复制依赖文件和 README
COPY pyproject.toml uv.lock README.md ./

# 安装 Python 依赖
RUN uv sync --frozen --no-dev

# 复制应用代码
COPY main.py ./
COPY tools/ ./tools/

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# 默认环境变量 (可在运行时覆盖)
ENV MCP_SERVER_URL=http://host.docker.internal:8000/mcp/sse
# ENV LLM_MODEL=gpt-4o
# ENV OPENAI_BASE_URL=https://api.openai.com/v1/

# 运行 Agent
CMD ["uv", "run", "python", "main.py"]
