"""ML-based game API routes."""
from __future__ import annotations

from typing import Optional, Literal, Dict
from datetime import datetime
import uuid

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from tictactoe import GameState
from tictactoe.ai import MLPlayer, MLServiceError
from ..config import settings


router = APIRouter(prefix="/api/v1/ml-games", tags=["ml-games"])

# In-memory storage for active ML games
_ml_games: Dict[str, dict] = {}


class CreateMLGameRequest(BaseModel):
    """Request to create a new ML game."""
    player_symbol: Literal["X", "O"] = Field(
        default="X",
        description="Symbol that the player will use (X or O)"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"player_symbol": "X"}
            ]
        }
    }


class MLMakeMoveRequest(BaseModel):
    """Request to make a move in an ML game."""
    row: int = Field(ge=1, le=3, description="Row number (1-3)")
    col: int = Field(ge=1, le=3, description="Column number (1-3)")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"row": 2, "col": 2}
            ]
        }
    }


class MoveInfo(BaseModel):
    """Information about a single move."""
    row: int
    col: int
    think_time_ms: Optional[int] = None


class MLGameResponse(BaseModel):
    """Response containing ML game state."""
    game_id: str
    player_symbol: Literal["X", "O"]
    ml_symbol: Literal["X", "O"]
    board: list[list[Optional[str]]]
    current_player: Literal["X", "O"]
    status: Literal["ongoing", "x_wins", "o_wins", "draw"]
    game_over: bool
    winner: Optional[Literal["X", "O"]] = None
    created_at: datetime
    ml_first_move: Optional[MoveInfo] = None


class MLMoveResponse(BaseModel):
    """Response after making a move in ML game."""
    human_move: MoveInfo
    ml_move: Optional[MoveInfo] = None
    board: list[list[Optional[str]]]
    current_player: Literal["X", "O"]
    status: Literal["ongoing", "x_wins", "o_wins", "draw"]
    game_over: bool
    winner: Optional[Literal["X", "O"]] = None


class MLHealthResponse(BaseModel):
    """ML service health status."""
    ml_service_available: bool
    ml_service_url: str


def _get_ml_player() -> MLPlayer:
    """Get ML player instance."""
    return MLPlayer(
        base_url=settings.ml_service_url,
        timeout=settings.ml_service_timeout
    )


def _convert_board_to_api_format(board_state: list[list[str]]) -> list[list[Optional[str]]]:
    """Convert internal board format to API format (None instead of space)."""
    return [
        [None if cell == " " else cell for cell in row]
        for row in board_state
    ]


def _convert_board_from_api_format(board: list[list[Optional[str]]]) -> list[list[str]]:
    """Convert API board format to internal format (space instead of None)."""
    return [
        [" " if cell is None else cell for cell in row]
        for row in board
    ]


@router.get(
    "/health",
    response_model=MLHealthResponse,
    summary="Check ML service health",
    description="Check if the ML service is available and responding."
)
async def ml_health_check() -> MLHealthResponse:
    """Check ML service availability."""
    ml_player = _get_ml_player()
    return MLHealthResponse(
        ml_service_available=ml_player.health_check(),
        ml_service_url=settings.ml_service_url
    )


@router.post(
    "",
    response_model=MLGameResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new ML game",
    description="Start a new TicTacToe game against the ML AI. If ML plays X, it will make the first move automatically."
)
async def create_ml_game(request: CreateMLGameRequest) -> MLGameResponse:
    """Create a new game against ML AI."""
    # Check ML service availability
    ml_player = _get_ml_player()
    if not ml_player.health_check():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "ml_service_unavailable",
                "message": f"ML service at {settings.ml_service_url} is not available",
                "hint": "Make sure the ML API is running"
            }
        )

    game_id = str(uuid.uuid4())
    game_state = GameState()
    ml_symbol = "O" if request.player_symbol == "X" else "X"

    ml_first_move = None

    # If ML plays first (player chose O), make ML move
    if ml_symbol == "X":
        try:
            import time
            start_time = time.time()
            move = ml_player.choose_move(game_state)
            think_time_ms = int((time.time() - start_time) * 1000)

            game_state = game_state.make_move(move[0], move[1])
            ml_first_move = MoveInfo(
                row=move[0],
                col=move[1],
                think_time_ms=think_time_ms
            )
        except MLServiceError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "error": "ml_service_error",
                    "message": str(e)
                }
            )

    # Store game
    _ml_games[game_id] = {
        "game_state": game_state,
        "player_symbol": request.player_symbol,
        "ml_symbol": ml_symbol,
        "created_at": datetime.now()
    }

    return MLGameResponse(
        game_id=game_id,
        player_symbol=request.player_symbol,
        ml_symbol=ml_symbol,
        board=_convert_board_to_api_format(game_state.board_state),
        current_player=game_state.current_player,
        status=game_state.game_status,
        game_over=game_state.game_status != "ongoing",
        winner=game_state.winner,
        created_at=_ml_games[game_id]["created_at"],
        ml_first_move=ml_first_move
    )


@router.get(
    "/{game_id}",
    response_model=MLGameResponse,
    summary="Get ML game state",
    description="Retrieve the current state of an ML game by its ID."
)
async def get_ml_game(game_id: str) -> MLGameResponse:
    """Get an ML game by ID."""
    if game_id not in _ml_games:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "game_not_found", "message": f"Game {game_id} not found"}
        )

    game_data = _ml_games[game_id]
    game_state = game_data["game_state"]

    return MLGameResponse(
        game_id=game_id,
        player_symbol=game_data["player_symbol"],
        ml_symbol=game_data["ml_symbol"],
        board=_convert_board_to_api_format(game_state.board_state),
        current_player=game_state.current_player,
        status=game_state.game_status,
        game_over=game_state.game_status != "ongoing",
        winner=game_state.winner,
        created_at=game_data["created_at"]
    )


@router.post(
    "/{game_id}/moves",
    response_model=MLMoveResponse,
    summary="Make a move in ML game",
    description="Make a move in the game. The ML AI will automatically respond with its move."
)
async def make_ml_move(game_id: str, request: MLMakeMoveRequest) -> MLMoveResponse:
    """Make a move in an ML game."""
    if game_id not in _ml_games:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "game_not_found", "message": f"Game {game_id} not found"}
        )

    game_data = _ml_games[game_id]
    game_state: GameState = game_data["game_state"]

    # Check if game is already over
    if game_state.game_status != "ongoing":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "game_over", "message": "Game is already over"}
        )

    # Validate move
    if (request.row, request.col) not in game_state.legal_moves():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "invalid_move",
                "message": f"Square ({request.row}, {request.col}) is not a valid move",
                "legal_moves": game_state.legal_moves()
            }
        )

    # Make human move
    import time
    start_time = time.time()
    game_state = game_state.make_move(request.row, request.col)
    human_think_time = int((time.time() - start_time) * 1000)

    human_move = MoveInfo(
        row=request.row,
        col=request.col,
        think_time_ms=human_think_time
    )

    ml_move = None

    # If game not over, ML makes a move
    if game_state.game_status == "ongoing":
        ml_player = _get_ml_player()

        try:
            start_time = time.time()
            move = ml_player.choose_move(game_state)
            ml_think_time = int((time.time() - start_time) * 1000)

            game_state = game_state.make_move(move[0], move[1])
            ml_move = MoveInfo(
                row=move[0],
                col=move[1],
                think_time_ms=ml_think_time
            )
        except MLServiceError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "error": "ml_service_error",
                    "message": str(e)
                }
            )

    # Update stored game state
    game_data["game_state"] = game_state

    return MLMoveResponse(
        human_move=human_move,
        ml_move=ml_move,
        board=_convert_board_to_api_format(game_state.board_state),
        current_player=game_state.current_player,
        status=game_state.game_status,
        game_over=game_state.game_status != "ongoing",
        winner=game_state.winner
    )


@router.delete(
    "/{game_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an ML game",
    description="Delete an ML game from memory."
)
async def delete_ml_game(game_id: str):
    """Delete an ML game."""
    if game_id not in _ml_games:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "game_not_found", "message": f"Game {game_id} not found"}
        )

    del _ml_games[game_id]
    return None


@router.get(
    "",
    summary="List ML games",
    description="List all active ML games."
)
async def list_ml_games():
    """List all ML games."""
    games = []
    for game_id, game_data in _ml_games.items():
        game_state = game_data["game_state"]
        games.append({
            "game_id": game_id,
            "player_symbol": game_data["player_symbol"],
            "ml_symbol": game_data["ml_symbol"],
            "status": game_state.game_status,
            "current_player": game_state.current_player,
            "created_at": game_data["created_at"]
        })

    return {"games": games, "total": len(games)}
