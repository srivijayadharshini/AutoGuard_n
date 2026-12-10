from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "AutoGuard"
    # Database connection (empty means use the existing local SQLite database)
    DATABASE_URL: str = ""

    # Email provider: smtp or brevo
    EMAIL_PROVIDER: str = "smtp"

    # Brevo HTTPS API
    BREVO_API_KEY: str = ""
    BREVO_API_URL: str = "https://api.brevo.com/v3/smtp/email"
    BREVO_TIMEOUT: int = 20

    # Google Apps Script HTTPS email gateway
    GOOGLE_APPS_SCRIPT_URL: str = ""
    GOOGLE_APPS_SCRIPT_TOKEN: str = ""
    GOOGLE_APPS_SCRIPT_TIMEOUT: int = 30

    # Existing SMTP configuration (retained as fallback)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_SENDER_EMAIL: str = ""
    SMTP_SENDER_NAME: str = "AutoGuard"
    SMTP_USE_TLS: bool = True
    SMTP_USE_SSL: bool = False
    SMTP_TIMEOUT: int = 20

    # Inbound email (IMAP)
    IMAP_HOST: str = "imap.gmail.com"
    IMAP_PORT: int = 993
    IMAP_USERNAME: str = ""
    IMAP_PASSWORD: str = ""
    IMAP_USE_SSL: bool = True
    INBOUND_EMAIL_ENABLED: bool = False
    INBOUND_EMAIL_POLL_INTERVAL_SECONDS: int = 30

    # Appointment email action links
    APP_BASE_URL: str = "http://127.0.0.1:8000"
    APPOINTMENT_ACTION_TOKEN_EXPIRY_MINUTES: int = 30

    # Temporary public access restriction
    PUBLIC_ACTION_ONLY_MODE: bool = False

    # Background notification worker
    NOTIFICATION_WORKER_ENABLED: bool = False
    NOTIFICATION_WORKER_POLL_INTERVAL_SECONDS: int = 5
    NOTIFICATION_WORKER_BATCH_SIZE: int = 10
    NOTIFICATION_STALE_CLAIM_TIMEOUT_MINUTES: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()