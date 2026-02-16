from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    database_url: str = "sqlite+aiosqlite:///./iphone_monitor.db"

    base_url: str = "https://www.tovgram.com"
    pages_to_parse: int = 20
    monitor_interval_minutes: int = 20
    daily_parse_hour: int = 0

    price_threshold_percent: int = 10
    min_samples_for_average: int = 3

    request_delay_seconds: float = 1.0
    max_retries: int = 3

    log_level: str = "INFO"
    log_file: str = "iphone_monitor.log"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
