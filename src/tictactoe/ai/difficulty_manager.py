"""
Dynamic Difficulty Manager for TicTacToe AI.

Automatically adjusts AI difficulty based on player performance,
ensuring an engaging and appropriately challenging experience.
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from .difficulty import DifficultyLevel, get_next_level, describe_difficulty


@dataclass
class PlayerStats:
    """
    Player performance statistics.

    Attributes:
        games_played: Total number of games played
        wins: Number of wins
        losses: Number of losses
        draws: Number of draws
        recent_games: List of recent game results ("win", "loss", "draw")
        avg_move_time: Average time per move in seconds (optional)
        mistakes_count: Number of suboptimal moves (optional)
    """
    games_played: int = 0
    wins: int = 0
    losses: int = 0
    draws: int = 0
    recent_games: list = None  # Last N game results
    avg_move_time: Optional[float] = None
    mistakes_count: Optional[int] = None

    def __post_init__(self):
        """Initialize recent_games if not provided."""
        if self.recent_games is None:
            self.recent_games = []

    @property
    def win_rate(self) -> float:
        """
        Calculate overall win rate.

        Returns:
            Win rate (0.0 to 1.0)
        """
        if self.games_played == 0:
            return 0.0
        return self.wins / self.games_played

    @property
    def recent_win_rate(self, window: int = 10) -> float:
        """
        Calculate win rate over recent games.

        Args:
            window: Number of recent games to consider

        Returns:
            Recent win rate (0.0 to 1.0)
        """
        if not self.recent_games:
            return 0.0

        recent = self.recent_games[-window:]
        wins = sum(1 for result in recent if result == "win")
        return wins / len(recent) if recent else 0.0

    def add_game_result(self, result: str):
        """
        Add a game result to stats.

        Args:
            result: "win", "loss", or "draw"
        """
        self.games_played += 1

        if result == "win":
            self.wins += 1
        elif result == "loss":
            self.losses += 1
        elif result == "draw":
            self.draws += 1

        self.recent_games.append(result)

        # Keep only last 20 games
        if len(self.recent_games) > 20:
            self.recent_games = self.recent_games[-20:]


class DifficultyManager:
    """
    Manages dynamic difficulty adjustment based on player performance.

    Adjusts AI difficulty level to maintain engagement:
    - If player winning too much → increase difficulty
    - If player losing too much → decrease difficulty
    - Otherwise keep difficulty stable
    """

    def __init__(
        self,
        initial_difficulty: DifficultyLevel = "intermediate",
        win_rate_threshold_high: float = 0.7,
        win_rate_threshold_low: float = 0.3,
        min_games_before_adjust: int = 3
    ):
        """
        Initialize difficulty manager.

        Args:
            initial_difficulty: Starting difficulty level
            win_rate_threshold_high: Win rate above which to increase difficulty
            win_rate_threshold_low: Win rate below which to decrease difficulty
            min_games_before_adjust: Minimum games before adjusting difficulty
        """
        self.current_difficulty = initial_difficulty
        self.win_rate_threshold_high = win_rate_threshold_high
        self.win_rate_threshold_low = win_rate_threshold_low
        self.min_games_before_adjust = min_games_before_adjust
        self.adjustment_history: list = []

    def get_difficulty(self, stats: PlayerStats) -> DifficultyLevel:
        """
        Get appropriate difficulty level based on player stats.

        Args:
            stats: PlayerStats object with player performance data

        Returns:
            Recommended difficulty level
        """
        # Not enough games to adjust
        if stats.games_played < self.min_games_before_adjust:
            return self.current_difficulty

        # Calculate recent win rate (last 10 games)
        recent_win_rate = stats.recent_win_rate

        # Determine if adjustment needed
        previous_difficulty = self.current_difficulty

        if recent_win_rate > self.win_rate_threshold_high:
            # Player winning too much - increase difficulty
            self.current_difficulty = get_next_level(self.current_difficulty, increase=True)
            reason = f"High win rate ({recent_win_rate:.1%})"

        elif recent_win_rate < self.win_rate_threshold_low:
            # Player losing too much - decrease difficulty
            self.current_difficulty = get_next_level(self.current_difficulty, increase=False)
            reason = f"Low win rate ({recent_win_rate:.1%})"

        else:
            # Win rate in good range - keep difficulty
            reason = f"Balanced win rate ({recent_win_rate:.1%})"

        # Log adjustment if changed
        if previous_difficulty != self.current_difficulty:
            self.adjustment_history.append({
                "from": previous_difficulty,
                "to": self.current_difficulty,
                "reason": reason,
                "games_played": stats.games_played,
                "win_rate": recent_win_rate
            })

        return self.current_difficulty

    def force_difficulty(self, difficulty: DifficultyLevel):
        """
        Manually set difficulty level.

        Args:
            difficulty: Difficulty level to set
        """
        self.current_difficulty = difficulty

    def get_adjustment_history(self) -> list:
        """
        Get history of difficulty adjustments.

        Returns:
            List of adjustment records
        """
        return self.adjustment_history

    def get_status(self) -> Dict[str, Any]:
        """
        Get current manager status.

        Returns:
            Dictionary with current difficulty and settings
        """
        return {
            "current_difficulty": self.current_difficulty,
            "description": describe_difficulty(self.current_difficulty),
            "win_rate_threshold_high": self.win_rate_threshold_high,
            "win_rate_threshold_low": self.win_rate_threshold_low,
            "min_games_before_adjust": self.min_games_before_adjust,
            "adjustments_made": len(self.adjustment_history)
        }

    def __repr__(self) -> str:
        """String representation."""
        return f"DifficultyManager(current={self.current_difficulty})"


# Global instance for convenience (can be replaced with dependency injection)
_global_manager: Optional[DifficultyManager] = None


def get_global_manager() -> DifficultyManager:
    """
    Get or create global difficulty manager instance.

    Returns:
        Global DifficultyManager instance
    """
    global _global_manager
    if _global_manager is None:
        _global_manager = DifficultyManager()
    return _global_manager


def set_global_manager(manager: DifficultyManager):
    """
    Set global difficulty manager instance.

    Args:
        manager: DifficultyManager to use globally
    """
    global _global_manager
    _global_manager = manager
