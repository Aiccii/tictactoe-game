"""API Configuration."""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # API Settings
    api_title: str = "TicTacToe API"
    api_version: str = "1.0.0"
    api_description: str = "REST API for TicTacToe game with AI opponents"

    # CORS Settings
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Database Settings
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "tictactoe"
    db_user: str = "tictactoe_user"
    db_password: str = "tictactoe_password"

    # ML Service Settings
    ml_service_url: str = "http://localhost:8000"
    ml_service_timeout: float = 5.0

    # RabbitMQ Settings
    rabbitmq_host: str = os.getenv("RABBITMQ_HOST", "localhost")
    rabbitmq_port: int = int(os.getenv("RABBITMQ_PORT", "5672"))
    rabbitmq_user: str = os.getenv("RABBITMQ_USER", "guest")
    rabbitmq_password: str = os.getenv("RABBITMQ_PASSWORD", "guest")

    @property
    def database_url(self) -> str:
        """Get database connection URL."""
        return f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()
