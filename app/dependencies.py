from fastapi import HTTPException, Request, Depends
from fastapi.security import APIKeyHeader
from app.config import settings
import time
from collections import defaultdict

# --- 1. 简单的内存限流器 ---
# 记录每个 IP 的访问时间
request_records = defaultdict(list)
RATE_LIMIT = 10  # 每分钟最多 10 次
WINDOW_SIZE = 60  # 时间窗口 60 秒


def check_rate_limit(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()

    # 清理 60 秒之前的记录
    request_records[client_ip] = [t for t in request_records[client_ip] if now - t < WINDOW_SIZE]

    if len(request_records[client_ip]) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="请求太频繁，请一分钟后再试")

    request_records[client_ip].append(now)


# --- 2. API Key 鉴权 ---
# 用 APIKeyHeader 声明安全方案，Swagger UI 才会显示 Authorize 按钮
# auto_error=False：让用户未提供时走我们自己的 401 逻辑，而不是 FastAPI 默认的 403
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify_api_key(x_api_key: str = Depends(api_key_header)):
    if not x_api_key or x_api_key != settings.API_KEY:
        raise HTTPException(status_code=401, detail="无效的 API Key，拒绝访问")
    return x_api_key