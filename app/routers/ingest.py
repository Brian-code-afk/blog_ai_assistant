from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import AsyncSessionLocal
from app.services.ingest_service import process_ingest
from app.dependencies import verify_api_key, check_rate_limit

router = APIRouter()


# 依赖注入：获取数据库 Session
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


# 这是一个包装给后台任务跑的函数，因为后台任务不能直接传带有生命周期的 db 对象
async def run_ingest_background():
    # 重新开一个 session 供后台独立使用
    async with AsyncSessionLocal() as db:
        await process_ingest(db)


@router.post("/ingest", dependencies=[Depends(verify_api_key), Depends(check_rate_limit)])
async def trigger_ingest(background_tasks: BackgroundTasks):
    """
    触发博客数据同步（后台执行，立刻返回）
    """
    # 把任务扔进后台，接口立刻返回
    background_tasks.add_task(run_ingest_background)

    return {
        "status": "success",
        "message": "数据同步任务已进入后台队列，请稍后去数据库查看结果。"
    }