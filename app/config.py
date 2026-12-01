from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # 从 .env 自动读取
    DATABASE_URL: str
    EMBEDDING_BASE_URL: str
    EMBEDDING_API_KEY: str
    EMBEDDING_MODEL: str
    EMBEDDING_DIM: int
    LLM_BASE_URL: str
    LLM_API_KEY: str
    LLM_MODEL: str
    API_KEY: str
    TOP_K: int
    SIM_THRESHOLD: float

    # 数据同步调度：SYNC_ON_STARTUP 控制启动时是否同步一次；
    # SYNC_INTERVAL_SECONDS=0 表示不开启定时循环（开发默认），>0 则每隔 N 秒检查一次（部署设 300）
    SYNC_ON_STARTUP: bool = True
    SYNC_INTERVAL_SECONDS: int = 0

    class Config:
        env_file = ".env"

settings = Settings()