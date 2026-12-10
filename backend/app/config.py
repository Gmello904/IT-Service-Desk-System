from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://servicedesk:servicedesk@db:5432/servicedesk"
    secret_key: str = "change-me-in-production"
    access_token_minutes: int = 60 * 8
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Email (leave smtp_host empty to just log notifications)
    smtp_host: str = ""
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = "servicedesk@example.com"

    # Seeded admin account (created on first start if no users exist)
    seed_admin_email: str = "admin@example.com"
    seed_admin_password: str = "admin123"
    seed_demo_data: bool = True


settings = Settings()
