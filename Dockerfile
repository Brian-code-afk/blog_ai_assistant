# 博客智能问答 API 运行镜像
# 构建：docker build -t blog-ai-assistant .
FROM python:3.13-slim

# 不写 .pyc、日志不缓冲（方便看流式/启动日志）
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 先单独复制依赖清单，命中 Docker 层缓存：改业务代码时无需重装依赖
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 只复制运行所需文件，避免把 .venv / .git / .env 打进镜像
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini
COPY run_ingest.py ./run_ingest.py
COPY entrypoint.sh ./entrypoint.sh

# 以非 root 用户运行
RUN adduser --disabled-password --gecos "" appuser \
    && chmod +x /app/entrypoint.sh \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/')" || exit 1

# 由 entrypoint.sh 负责：等待数据库就绪 -> alembic upgrade head -> 启动服务。
# 所有配置（尤其 DATABASE_URL）由环境变量注入，切勿把 .env 编进镜像。
ENTRYPOINT ["./entrypoint.sh"]
