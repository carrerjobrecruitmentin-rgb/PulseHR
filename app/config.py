from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    app_name: str = "PulseHR — Python HRMS, QR Attendance & CTC Payroll"
    secret_key: str = "pulsehr-dev-secret-key-change-in-production-2026"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12

    # SQLite default makes DBeaver connection effortless (./data/hrms.db)
    # Switch DATABASE_URL to PostgreSQL/MySQL in production via env var.
    database_url: str = f"sqlite:///{(DATA_DIR / 'hrms.db').as_posix()}"

    public_base_url: str = ""

    # Temporary Office Wi-Fi settings for QR Check-In
    office_wifi_ssid: str = "maze 5g"
    office_wifi_alias: str = "maze 5"
    allowed_subnets: str = "192.168.1.0/24,127.0.0.1/32,::1/128"
    allowed_public_ips: str = ""
    strict_wifi_check: bool = True
    qr_token_ttl_seconds: int = 300
    app_timezone: str = "Asia/Kolkata"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
