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

    class Config:
        env_file = ".env"

settings = Settings()