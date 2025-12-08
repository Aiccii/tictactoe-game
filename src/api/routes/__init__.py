"""API route modules."""
from .games import router as games_router
from .ml_games import router as ml_games_router

__all__ = ["games_router", "ml_games_router"]
