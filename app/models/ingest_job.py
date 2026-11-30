from sqlalchemy import Column, String, Integer, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime, timezone
import uuid
from app.db.base import Base

class IngestJob(Base):
    __tablename__ = "ingest_jobs"

    job_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(String(20), default="pending")
    total_articles = Column(Integer, default=0)
    done_articles = Column(Integer, default=0)
    total_chunks = Column(Integer, default=0)
    failed_chunks = Column(Integer, default=0)
    error_detail = Column(Text)
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    finished_at = Column(DateTime(timezone=True))
    triggered_by = Column(String(50))