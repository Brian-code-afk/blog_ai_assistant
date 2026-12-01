"""同步调度：指纹检测（避免无变化时的全量重算）+ 并发锁 + 指纹持久化。"""
import asyncio
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models.sync_state import SyncState
from app.services.blog_client import fetch_article_list, compute_fingerprint
from app.services.ingest_service import process_ingest

FINGERPRINT_KEY = "article_list_fingerprint"

# 进程内锁：防止定时任务和手动触发 /api/ingest 同时跑，避免同时删插数据库
_sync_lock = asyncio.Lock()


async def _read_fingerprint(db: AsyncSession) -> Optional[str]:
    row = await db.get(SyncState, FINGERPRINT_KEY)
    return row.value if row else None


async def _write_fingerprint(db: AsyncSession, value: str) -> None:
    row = await db.get(SyncState, FINGERPRINT_KEY)
    if row is None:
        db.add(SyncState(key=FINGERPRINT_KEY, value=value))
    else:
        row.value = value


async def sync_if_changed(force: bool = False) -> str:
    """检查文章是否有变化，有变化才执行完整同步。

    返回状态：
      - "synced"  本次执行了同步
      - "skipped" 指纹未变，跳过
      - "failed"  同步过程出错（错误已记录日志，不影响调用方）
    """
    async with _sync_lock:
        # 指纹检测只需要拉列表（1 个 HTTP 请求），不拉正文、不向量化
        try:
            articles = await fetch_article_list()
            current_fp = compute_fingerprint(articles)
        except Exception as e:
            print(f"[sync] 指纹计算失败，本次跳过: {e}")
            return "failed"

        async with AsyncSessionLocal() as db:
            if not force:
                old_fp = await _read_fingerprint(db)
                if old_fp == current_fp:
                    print("[sync] 文章无变化，跳过同步（零 embedding 消耗）")
                    return "skipped"

            print(f"[sync] 检测到文章变化，开始同步（指纹 {current_fp[:12]}...）")
            try:
                await process_ingest(db)
                await _write_fingerprint(db, current_fp)
                await db.commit()
                print("[sync] 同步完成，指纹已更新")
                return "synced"
            except Exception as e:
                await db.rollback()
                print(f"[sync] 同步失败，已回滚: {e}")
                return "failed"
