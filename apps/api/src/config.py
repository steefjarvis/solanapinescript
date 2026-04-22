from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str = "jarvis"
    postgres_password: str = "jarvis_dev_change_me"
    postgres_db: str = "jarvis"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    redis_host: str = "localhost"
    redis_port: int = 6379

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_log_level: str = "INFO"
    api_cors_origins: str = "http://localhost:3000"

    anthropic_api_key: str = ""
    claude_model_sonnet: str = "claude-sonnet-4-6"
    claude_model_haiku: str = "claude-haiku-4-5-20251001"

    binance_api_key: str = ""
    binance_api_secret: str = ""
    binance_testnet: bool = True

    execution_mode: Literal["testnet", "paper", "real"] = "testnet"
    webhook_hmac_secret: str = "change_me_in_prod"
    webhook_ip_allowlist: str = ""

    cryptopanic_api_key: str = ""
    coinglass_api_key: str = ""
    helius_api_key: str = ""
    fred_api_key: str = ""

    risk_daily_loss_pct: float = 3.0
    risk_consec_losses: int = 4
    risk_max_leverage: int = 10
    risk_default_per_trade_pct: float = 1.0

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def sync_database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.api_cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
