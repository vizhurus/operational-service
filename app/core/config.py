from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://op_user:op_password@localhost:5432/operational_db"
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_topic_events: str = "rolling_stock_events"
    kafka_topic_idle: str = "idle_events"


settings = Settings()
