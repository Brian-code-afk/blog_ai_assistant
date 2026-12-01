from sqlalchemy import Column, String, DateTime
from datetime import datetime, timezone
from app.db.base import Base


class SyncState(Base):
    """同步状态表：记录文章列表指纹，用于判断是否有变化需要重新同步。"""
    __tablename__ = "sync_state"

    key = Column(String(100), primary_key=True)
    value = Column(String(500), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
