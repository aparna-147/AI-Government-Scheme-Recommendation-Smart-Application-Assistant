from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Government Scheme Assistant"
    database_url: str = "sqlite:///./scheme_assistant.db"
    secret_key: str = "change-this-secret-before-production"
    algorithm: str = "HS256"
    access_token_minutes: int = 1440
    upload_dir: str = "uploads"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    twilio_account_sid: str | None = None
    twilio_auth_token: str | None = None
    twilio_from_number: str | None = None
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
