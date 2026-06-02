from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    DASHSCOPE_API_KEY: str = ""
    DATABASE_URL: str = "sqlite+aiosqlite:///./data.db"
    KNOWLEDGE_BASE_DIR: str = "./knowledge_base"
    VECTOR_STORE_DIR: str = "./knowledge_base/vector_store"
    EMBEDDING_MODEL: str = "text-embedding-v3"
    LLM_MODEL: str = "qwen-turbo"
    TOP_K: int = 3
    ADMIN_PASSWORD: str = "lingshan2026"

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")


@lru_cache()
def get_settings():
    return Settings()
