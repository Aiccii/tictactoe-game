"""FastAPI dependencies for dependency injection."""
from fastapi import Depends
from .config import settings
from .services import GameService


def get_game_service() -> GameService:
    """
    Dependency that provides GameService instance.

    Returns:
        GameService instance configured with database connection
    """
    return GameService(
        db_host=settings.db_host,
        db_port=settings.db_port,
        db_name=settings.db_name,
        db_user=settings.db_user,
        db_password=settings.db_password
    )
