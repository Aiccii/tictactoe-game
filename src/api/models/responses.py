"""Response models for API endpoints."""
from typing import Optional, Literal, Any
from datetime import datetime
from pydantic import BaseModel, Field


BoardType = list[list[Optional[Literal["X", "O"]]]]
MoveType = tuple[int, int]


class MoveInfo(BaseModel):
    """Information about a single move."""
    row: int = Field(description="Row number (1-3)")
    col: int = Field(description="Column number (1-3)")
    confidence: Optional[float] = Field(None, description="AI confidence score (0-1)")
    think_time_ms: Optional[int] = Field(None, description="Time taken to compute move in milliseconds")


class GameResponse(BaseModel):
    """Response containing full game state."""

    game_id: str = Field(description="Unique game identifier")
    mode: Literal["pvp", "pvai", "pvml"]
    player_symbol: Literal["X", "O"]
    ai_symbol: Optional[Literal["X", "O"]] = None
    ai_difficulty: Optional[str] = None
    board: BoardType = Field(description="3x3 board state")
    current_player: Literal["X", "O"]
    status: Literal["ongoing", "x_wins", "o_wins", "draw"]
    game_over: bool
    winner: Optional[Literal["X", "O"]] = None
    winning_line: Optional[list[MoveType]] = None
    created_at: datetime
    ai_first_move: Optional[MoveInfo] = Field(
        None,
        description="AI's first move if AI plays X"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "game_id": "550e8400-e29b-41d4-a716-446655440000",
                    "mode": "pvai",
                    "player_symbol": "X",
                    "ai_symbol": "O",
                    "ai_difficulty": "intermediate",
                    "board": [[None, None, None], [None, None, None], [None, None, None]],
                    "current_player": "X",
                    "status": "ongoing",
                    "game_over": False,
                    "winner": None,
                    "winning_line": None,
                    "created_at": "2025-12-03T10:30:00Z",
                    "ai_first_move": None
                }
            ]
        }
    }


class MoveResponse(BaseModel):
    """Response after making a move."""

    human_move: MoveInfo = Field(description="The move made by the human player")
    ai_move: Optional[MoveInfo] = Field(
        None,
        description="AI's response move (in pvai or pvml mode)"
    )
    board: BoardType = Field(description="Updated board state")
    current_player: Literal["X", "O"] = Field(description="Next player to move")
    status: Literal["ongoing", "x_wins", "o_wins", "draw"]
    game_over: bool
    winner: Optional[Literal["X", "O"]] = None
    winning_line: Optional[list[MoveType]] = None


class BoardResponse(BaseModel):
    """Response containing just the board state."""

    board: BoardType
    current_player: Literal["X", "O"]
    status: Literal["ongoing", "x_wins", "o_wins", "draw"]
    legal_moves: list[MoveType] = Field(description="List of legal moves")


class GameSummary(BaseModel):
    """Summary of a game for list responses."""

    game_id: str
    mode: Literal["pvp", "pvai", "pvml"]
    status: Literal["ongoing", "x_wins", "o_wins", "draw"]
    current_player: Literal["X", "O"]
    created_at: datetime


class GameListResponse(BaseModel):
    """Response containing list of games."""

    games: list[GameSummary]
    total: int


class ErrorResponse(BaseModel):
    """Error response."""

    error: str = Field(description="Error code/type")
    message: str = Field(description="Human-readable error message")
    details: Optional[dict[str, Any]] = Field(None, description="Additional error details")
    legal_moves: Optional[list[MoveType]] = Field(
        None,
        description="Legal moves (provided for invalid_move errors)"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "error": "invalid_move",
                    "message": "Square (1, 2) is already occupied",
                    "legal_moves": [[1, 1], [1, 3], [2, 1]]
                }
            ]
        }
    }
