"""
Application configuration loaded from environment variables.
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings from environment variables."""

    # Application
    app_env: str = os.getenv("APP_ENV", "development")
    app_debug: bool = os.getenv("APP_DEBUG", "true").lower() == "true"
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")

    # LLM Providers
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    deepseek_api_key: str = os.getenv("DEEPSEEK_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")

    # Database (Supabase PostgreSQL connection string)
    # Format: postgresql://postgres.[REF]:[PASSWORD]@aws-0-us-east-1.pooler.supabase.com:6543/postgres
    database_url: str = os.getenv("DATABASE_URL", "")

    # External APIs
    news_api_key: str = os.getenv("NEWS_API_KEY", "")
    weather_api_key: str = os.getenv("WEATHER_API_KEY", "")
    customs_api_key: str = os.getenv("CUSTOMS_API_KEY", "")

    # Auth
    jwt_secret: str = os.getenv("JWT_SECRET", "change-me-in-production")

    # Monitoring
    sentry_dsn: str = os.getenv("SENTRY_DSN", "")

    # Feature Flags
    enable_email_notifications: bool = os.getenv("ENABLE_EMAIL_NOTIFICATIONS", "false").lower() == "true"
    enable_slack_integration: bool = os.getenv("ENABLE_SLACK_INTEGRATION", "false").lower() == "true"
    default_llm_provider: str = os.getenv("DEFAULT_LLM_PROVIDER", "deepseek")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    model_config = {"env_file": ".env", "extra": "allow"}


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
