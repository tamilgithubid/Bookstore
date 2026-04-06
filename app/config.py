"""
Application configuration using Pydantic BaseSettings.

WHY BaseSettings instead of os.getenv()?
- Type validation: DATABASE_URL must be a string, RATE_LIMIT must be an int
- Default values: no need for `os.getenv("KEY", "default")` scattered everywhere
- .env file support: automatically loads from .env file
- Documentation: type hints serve as self-documenting config schema
- Centralized: one place to see ALL configuration the app needs
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    All configuration is loaded from environment variables or .env file.
    This follows the 12-factor app methodology: config lives in the environment,
    not in code.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://bookstore:bookstore123@localhost:5432/bookstore_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = "change-this-to-a-random-secret-key"
    ADMIN_API_KEY: str = "super-secret-admin-key-change-in-production"

    # Rate limiting (requests per minute)
    DEFAULT_RATE_LIMIT_FREE: int = 100
    DEFAULT_RATE_LIMIT_PRO: int = 1000
    RATE_LIMIT_WINDOW_SECONDS: int = 60


# Singleton instance — imported throughout the app
settings = Settings()
