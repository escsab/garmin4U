from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'Garmin4U API'
    app_env: str = 'development'
    app_port: int = 8000

    database_url: str = Field(default='sqlite:///./data/garmin4u.db')

    garmin_connector: str = Field(default='mock')
    garmin_username: str | None = None
    garmin_password: str | None = None
    garmin_tokenstore: str | None = Field(default='~/.garth')

    ai_provider: str = Field(default='mock')
    openai_api_key: str | None = None
    openai_model: str = Field(default='gpt-5.4-mini')

    sync_default_lookback_days: int = 30


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
