import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.routers import chat, ingest
from app.config import settings

# 1. 配置日志格式
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# ---------- 数据同步调度 ----------
async def _startup_sync():
    """启动时后台同步一次；失败只记日志，不影响服务启动。"""
    from app.services.sync_service import sync_if_changed
    try:
        result = await sync_if_changed(force=True)
        logger.info(f"[sync] 启动同步结果: {result}")
    except Exception as e:
        logger.error(f"[sync] 启动同步异常（不影响服务启动）: {e}")


async def _sync_loop(interval: int):
    """定时检查文章是否有变化；interval 秒一轮，0 表示不启用。"""
    from app.services.sync_service import sync_if_changed
    logger.info(f"[sync] 定时同步已启用，每 {interval} 秒检查一次")
    while True:
        await asyncio.sleep(interval)
        try:
            result = await sync_if_changed(force=False)
            if result == "synced":
                logger.info("[sync] 定时检测：文章有更新，已同步")
        except Exception as e:
            # 单轮失败不能让整个循环退出
            logger.error(f"[sync] 定时同步本轮失败（下轮继续）: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动阶段
    if settings.SYNC_ON_STARTUP:
        # 放后台任务，不阻塞服务起来；数据库暂时不可达也不会拖垮启动
        asyncio.create_task(_startup_sync())
    if settings.SYNC_INTERVAL_SECONDS > 0:
        task = asyncio.create_task(_sync_loop(settings.SYNC_INTERVAL_SECONDS))
    else:
        task = None
    yield
    # 关闭阶段：取消定时循环，避免退出时报错
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Blog AI Assistant API", lifespan=lifespan)

# 2. 配置跨域（允许所有前端域名访问，以后如果有特定域名可以在这里改）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 3. 全局请求日志中间件（记录每个请求的耗时）
@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    start_time = time.time()

    # 给请求打上 request_id 标签
    logger.info(f"[{request_id}] 开始请求: {request.method} {request.url.path}")

    try:
        response = await call_next(request)
        process_time = (time.time() - start_time) * 1000
        logger.info(f"[{request_id}] 请求完成: 状态码 {response.status_code} | 耗时 {process_time:.2f}ms")
        return response
    except Exception as e:
        logger.error(f"[{request_id}] 请求异常: {str(e)}")
        raise e


# 4. 全局异常拦截（防止把底层的代码堆栈暴露给黑客）
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"未捕获的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"code": 500, "message": "服务器内部错误，请稍后再试。", "data": None}
    )


# 5. 挂载路由
app.include_router(chat.router, prefix="/api", tags=["Chat"])
app.include_router(ingest.router, prefix="/api", tags=["Ingest"])


@app.get("/")
def read_root():
    return {"message": "Blog AI Assistant is running!"}