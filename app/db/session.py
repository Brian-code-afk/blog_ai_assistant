from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.config import settings

# 创建异步引擎
engine = create_async_engine(settings.DATABASE_URL, echo=False)

# 创建 Session 工厂
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)