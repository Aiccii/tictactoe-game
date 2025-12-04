"""Request models for API endpoints."""
from typing import Optional, Literal, List
from pydantic import BaseModel, Field, field_validator


class PlayerInfo(BaseModel):
    """Player information for adaptive difficulty."""

    player_id: Optional[str] = Field(
        default=None,
        description="Unique identifier for the player (optional)"
    )
    username: Optional[str] = Field(
        default=None,
        description="Player username"
    )
    games_played: int = Field(
        default=0,
        ge=0,
        description="Total number of games played by this player"
    )
    wins: int = Field(
        default=0,
        ge=0,
        description="Number of wins"
    )
    losses: int = Field(
        default=0,
        ge=0,
        description="Number of losses"
    )
    draws: int = Field(
        default=0,
        ge=0,
        description="Number of draws"
    )
    recent_games: List[Literal["win", "loss", "draw"]] = Field(
        default_factory=list,
        description="List of recent game results (last 10-20 games)"
    )
    avg_move_time: Optional[float] = Field(
        default=None,
        ge=0,
        description="Average time per move in seconds (optional)"
    )
    mistakes_count: Optional[int] = Field(
        default=None,
        ge=0,
        description="Number of suboptimal moves in recent games (optional)"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "player_id": "player123",
                    "username": "john_doe",
                    "games_played": 15,
                    "wins": 8,
                    "losses": 5,
                    "draws": 2,
                    "recent_games": ["win", "loss", "win", "win", "draw"],
                    "avg_move_time": 3.5,
                    "mistakes_count": 12
                }
            ]
        }
    }


class CreateGameRequest(BaseModel):
    """Request to create a new game."""

    mode: Literal["pvp", "pvai"] = Field(
        description="Game mode: player vs player or player vs AI"
    )
    player_symbol: Literal["X", "O"] = Field(
        default="X",
        description="Symbol that the player will use (X or O)"
    )
    ai_difficulty: Optional[Literal["random", "beginner", "intermediate", "advanced", "expert"]] = Field(
        default="intermediate",
        description="AI difficulty level (only used in pvai mode, ignored if adaptive_difficulty is True)"
    )
    adaptive_difficulty: bool = Field(
        default=False,
        description="Enable adaptive difficulty adjustment based on player performance"
    )
    player1_info: Optional[PlayerInfo] = Field(
        default=None,
        description="Player 1 information (X player in pvp, or human player in pvai). Required if adaptive_difficulty is True."
    )
    player2_info: Optional[PlayerInfo] = Field(
        default=None,
        description="Player 2 information (O player in pvp). Not used in pvai mode."
    )

    @field_validator("ai_difficulty")
    @classmethod
    def validate_ai_difficulty(cls, v, info):
        """Ensure ai_difficulty is provided for pvai mode."""
        mode = info.data.get("mode")
        if mode == "pvai" and v is None:
            return "intermediate"  # Default for pvai
        return v

    @field_validator("player1_info")
    @classmethod
    def validate_player1_info(cls, v, info):
        """Ensure player1_info is provided when adaptive_difficulty is True."""
        adaptive = info.data.get("adaptive_difficulty", False)
        if adaptive and v is None:
            raise ValueError("player1_info is required when adaptive_difficulty is True")
        return v

    @field_validator("player2_info")
    @classmethod
    def validate_player2_info(cls, v, info):
        """Ensure player2_info is provided for pvp with adaptive difficulty."""
        mode = info.data.get("mode")
        adaptive = info.data.get("adaptive_difficulty", False)
        if mode == "pvp" and adaptive and v is None:
            raise ValueError("player2_info is required for pvp mode when adaptive_difficulty is True")
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "mode": "pvai",
                    "player_symbol": "X",
                    "ai_difficulty": "intermediate",
                    "adaptive_difficulty": False
                },
                {
                    "mode": "pvai",
                    "player_symbol": "X",
                    "adaptive_difficulty": True,
                    "player1_info": {
                        "username": "john_doe",
                        "games_played": 15,
                        "wins": 8,
                        "losses": 5,
                        "draws": 2,
                        "recent_games": ["win", "loss", "win", "win", "draw"]
                    }
                },
                {
                    "mode": "pvp",
                    "player_symbol": "X",
                    "adaptive_difficulty": False,
                    "player1_info": {
                        "username": "player1"
                    },
                    "player2_info": {
                        "username": "player2"
                    }
                }
            ]
        }
    }


class MakeMoveRequest(BaseModel):
    """Request to make a move in a game."""

    row: int = Field(ge=1, le=3, description="Row number (1-3)")
    col: int = Field(ge=1, le=3, description="Column number (1-3)")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"row": 2, "col": 2}
            ]
        }
    }
