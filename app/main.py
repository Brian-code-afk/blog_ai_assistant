import logging
import time
import uuid
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.routers import chat, ingest

# 1. 配置日志格式
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Blog AI Assistant API")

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