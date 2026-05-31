from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://nabdha:password@localhost:5432/nabdha"
    DATABASE_URL_SYNC: str = "postgresql://nabdha:password@localhost:5432/nabdha"
    REDIS_URL: str = "redis://localhost:6379/0"

    MIMO_API_KEY: str = ""
    MIMO_ENDPOINT: str = "https://api.mimo.ai/v2.5/flash/chat"

    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = "whatsapp:+14155238886"

    FIREBASE_CREDENTIALS_PATH: str = "./firebase-credentials.json"

    APP_SECRET_KEY: str = "change-this"
    APP_DEBUG: bool = False
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    ANALYSIS_BATCH_SIZE: int = 50
    ANALYSIS_CONCURRENCY: int = 20
    ALERT_CHECK_INTERVAL: int = 30
    SCRAPE_INTERVAL: int = 300

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
