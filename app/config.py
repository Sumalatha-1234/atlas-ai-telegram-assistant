"""
Centralised application configuration.

Every secret and tunable value is read from environment variables (via a
.env file in development, or real environment variables in production /
Docker). Nothing is hard-coded, per the "environment variables for secrets"
requirement.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Telegram ---
    telegram_bot_token: str = ""
    telegram_webhook_url: str = ""
    telegram_webhook_secret: str = "change-me"
    telegram_api_base: str = "https://api.telegram.org"

    # --- LLM (OpenAI-compatible) ---
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.4
    llm_max_tokens: int = 800

    # --- Live data providers ---
    news_api_key: str = ""
    news_api_base_url: str = "https://newsapi.org/v2"
    market_data_api_key: str = ""
    market_data_base_url: str = "https://www.alphavantage.co/query"
    search_api_key: str = ""
    search_api_base_url: str = "https://api.tavily.com"

    # --- App ---
    database_url: str = "sqlite:///./data/atlas.db"
    app_timezone: str = "UTC"
    log_level: str = "INFO"
    environment: str = "development"


@lru_cache
def get_settings() -> Settings:
    """Settings are cached so the .env file is only parsed once per process."""
    return Settings()
