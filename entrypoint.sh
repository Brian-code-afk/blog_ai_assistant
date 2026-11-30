#!/bin/sh
# 容器启动入口：等数据库就绪 -> 应用迁移 -> 启动 API
set -e

echo "[entrypoint] 等待数据库就绪..."

# 直接用 Python 解析 DATABASE_URL 的 host/port 做 TCP 探测，
# 无需额外安装 netcat 等工具（slim 镜像里没有）。
python - <<'PY'
import os
import socket
import sys
import time
from urllib.parse import urlparse

url = os.environ["DATABASE_URL"]
parsed = urlparse(url)
host = parsed.hostname
port = parsed.port or 5432

for attempt in range(1, 31):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"[entrypoint] 数据库已就绪: {host}:{port} (第 {attempt} 次探测)")
            sys.exit(0)
    except OSError:
        if attempt % 5 == 0:
            print(f"[entrypoint] 数据库仍未就绪，已等待 {attempt * 2} 秒...", flush=True)
        time.sleep(2)

print(f"[entrypoint] 等待数据库超时（{host}:{port}），请检查网络和 DATABASE_URL", file=sys.stderr)
sys.exit(1)
PY

echo "[entrypoint] 应用数据库迁移..."
alembic upgrade head

echo "[entrypoint] 启动 API 服务..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
