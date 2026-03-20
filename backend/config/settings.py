from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    app_name: str = "AutoSpider Studio"
    debug: bool = True
    
    database_url: str = "sqlite+aiosqlite:///./autospider.db"
    redis_url: str = "redis://localhost:6379/0"
    
    secret_key: str = "your-secret-key-change-in-production"
    access_token_expire_minutes: int = 60 * 24 * 7
    
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    
    playwright_browser: str = "chromium"
    max_concurrent_tasks: int = 10
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()
