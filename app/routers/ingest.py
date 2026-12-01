from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from app.services.sync_service import sync_if_changed
from app.dependencies import verify_api_key, check_rate_limit

router = APIRouter()


# 后台任务包装：独立执行同步，接口无需等待
async def run_ingest_background(force: bool = False):
    return await sync_if_changed(force=force)


@router.post("/ingest", dependencies=[Depends(verify_api_key), Depends(check_rate_limit)])
async def trigger_ingest(
    background_tasks: BackgroundTasks,
    force: bool = False,
):
    """
    触发博客数据同步（后台执行，立刻返回）。

    force=false（默认）：先比对指纹，文章无变化则跳过，避免浪费 embedding 额度。
    force=true：忽略指纹，强制完整同步一次。
    """
    background_tasks.add_task(run_ingest_background, force)
    return {
        "status": "success",
        "message": "数据同步任务已进入后台队列，请稍后查看服务日志了解结果。"
    }
