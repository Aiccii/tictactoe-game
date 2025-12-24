"""Game management API routes."""
from fastapi import APIRouter, HTTPException, Depends, status
from typing import Optional
from pydantic import BaseModel

from ..models import (
    CreateGameRequest,
    MakeMoveRequest,
    GameResponse,
    MoveResponse,
    BoardResponse,
    ErrorResponse,
    GameListResponse,
    GameSummary,
)
from ..services import GameService
from ..services.game_service import GameNotFoundError, InvalidMoveError, MLServiceUnavailableError
from ..dependencies import get_game_service


class MLHealthResponse(BaseModel):
    """ML service health status."""
    ml_service_available: bool
    ml_service_url: str


router = APIRouter(prefix="/api/v1/games", tags=["games"])


@router.get(
    "/ml-health",
    response_model=MLHealthResponse,
    summary="Check ML service health",
    description="Check if the ML service is available and responding. Use this before creating pvml games."
)
async def ml_health_check(
    game_service: GameService = Depends(get_game_service)
) -> MLHealthResponse:
    """Check ML service availability."""
    health_info = game_service.ml_health_check()
    return MLHealthResponse(**health_info)


@router.post(
    "",
    response_model=GameResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new game",
    description="Start a new TicTacToe game. Supports PvP, PvAI (MCTS), and PvML (neural network) modes. If AI plays X, it will make the first move automatically."
)
async def create_game(
    request: CreateGameRequest,
    game_service: GameService = Depends(get_game_service)
) -> GameResponse:
    """Create a new game."""
    try:
        game_info = game_service.create_game(
            mode=request.mode,
            player_symbol=request.player_symbol,
            ai_difficulty=request.ai_difficulty,
            adaptive_difficulty=request.adaptive_difficulty,
            player1_info=request.player1_info,
            player2_info=request.player2_info
        )

        # Remove internal fields
        game_info.pop("ai_instance", None)

        return GameResponse(**game_info)
    except MLServiceUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "ml_service_unavailable",
                "message": str(e),
                "hint": "Make sure the ML API is running"
            }
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/{game_id}",
    response_model=GameResponse,
    summary="Get game state",
    description="Retrieve the current state of a game by its ID.",
    responses={
        404: {"model": ErrorResponse, "description": "Game not found"}
    }
)
async def get_game(
    game_id: str,
    game_service: GameService = Depends(get_game_service)
) -> GameResponse:
    """Get a game by ID."""
    try:
        game_info = game_service.get_game(game_id)
        return GameResponse(**game_info)
    except GameNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "game_not_found", "message": str(e)}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete(
    "/{game_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a game",
    description="Delete a game and all its associated data.",
    responses={
        404: {"model": ErrorResponse, "description": "Game not found"}
    }
)
async def delete_game(
    game_id: str,
    game_service: GameService = Depends(get_game_service)
):
    """Delete a game."""
    try:
        game_service.delete_game(game_id)
        return None
    except GameNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "game_not_found", "message": str(e)}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "",
    response_model=GameListResponse,
    summary="List games",
    description="List all games, optionally filtered by status."
)
async def list_games(
    game_status: Optional[str] = None,
    game_service: GameService = Depends(get_game_service)
) -> GameListResponse:
    """List all games."""
    try:
        games = game_service.list_games(game_status)
        return GameListResponse(
            games=[GameSummary(**game) for game in games],
            total=len(games)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post(
    "/{game_id}/moves",
    response_model=MoveResponse,
    summary="Make a move",
    description="Make a move in the game. If playing against AI (MCTS or ML), the AI will automatically respond with its move.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid move"},
        404: {"model": ErrorResponse, "description": "Game not found"},
        503: {"model": ErrorResponse, "description": "ML service unavailable (for pvml games)"}
    }
)
async def make_move(
    game_id: str,
    request: MakeMoveRequest,
    game_service: GameService = Depends(get_game_service)
) -> MoveResponse:
    """Make a move in the game."""
    try:
        result = game_service.make_move(game_id, request.row, request.col)
        return MoveResponse(**result)
    except GameNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "game_not_found", "message": str(e)}
        )
    except MLServiceUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "ml_service_unavailable",
                "message": str(e),
                "hint": "Make sure the ML API is running"
            }
        )
    except InvalidMoveError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "invalid_move",
                "message": str(e),
                "legal_moves": e.legal_moves
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get(
    "/{game_id}/board",
    response_model=BoardResponse,
    summary="Get board state",
    description="Get the current board state and legal moves for a game.",
    responses={
        404: {"model": ErrorResponse, "description": "Game not found"}
    }
)
async def get_board(
    game_id: str,
    game_service: GameService = Depends(get_game_service)
) -> BoardResponse:
    """Get board state for a game."""
    try:
        board_info = game_service.get_board(game_id)
        return BoardResponse(**board_info)
    except GameNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "game_not_found", "message": str(e)}
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
