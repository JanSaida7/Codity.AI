"""
Configuration management for the application.

Uses Pydantic Settings to load configuration from environment variables
with validation and type checking.
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = Field(
        default="postgresql+psycopg://codity_user:codity_password@localhost:5432/codity_db",
        description="PostgreSQL connection string",
    )

    # JWT
    jwt_secret_key: str = Field(
        default="your-secret-key-change-this-in-production",
        description="Secret key for JWT encoding/decoding",
    )
    jwt_algorithm: str = Field(
        default="HS256",
        description="Algorithm for JWT signing",
    )
    jwt_expiration_hours: int = Field(
        default=24,
        description="JWT token expiration time in hours",
    )

    # API
    api_host: str = Field(
        default="0.0.0.0",
        description="API server host",
    )
    api_port: int = Field(
        default=8000,
        description="API server port",
    )
    debug: bool = Field(
        default=True,
        description="Enable debug mode",
    )

    # Worker
    worker_name: str = Field(
        default="worker-1",
        description="Worker process name",
    )
    worker_poll_interval_seconds: int = Field(
        default=5,
        description="Interval between queue polls in seconds",
    )
    worker_max_concurrent_jobs: int = Field(
        default=10,
        description="Maximum concurrent jobs a worker can execute",
    )

    # Scheduler
    scheduler_enabled: bool = Field(
        default=True,
        description="Enable APScheduler for scheduled jobs",
    )
    scheduler_poll_interval_seconds: int = Field(
        default=30,
        description="Interval between scheduler polls in seconds",
    )

    # Logging
    log_level: str = Field(
        default="INFO",
        description="Logging level",
    )

    class Config:
        """Pydantic settings configuration."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
