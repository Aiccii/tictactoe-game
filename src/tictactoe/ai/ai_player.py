"""
AI Player wrapper for TicTacToe.

Provides a high-level interface for AI players with difficulty levels,
combining MCTS with configurable randomness and strength.
"""

import random
from typing import Tuple, Dict, Any, Optional
from datetime import datetime

from .mcts import MCTS
from .difficulty import (
    DifficultyLevel,
    DifficultyConfig,
    get_difficulty_config,
    describe_difficulty
)


class TicTacToeAI:
    """
    AI Player for TicTacToe using MCTS.

    This class wraps MCTS with difficulty settings and provides
    epsilon-greedy move selection for varied skill levels.
    """

    def __init__(self, difficulty: DifficultyLevel = "intermediate"):
        """
        Initialize AI player with difficulty level.

        Args:
            difficulty: Difficulty level (random, beginner, intermediate, advanced, expert)
        """
        self.difficulty = difficulty
        self.config = get_difficulty_config(difficulty)
        self.mcts: Optional[MCTS] = None
        self.last_move_stats: Optional[Dict[str, Any]] = None

    def choose_move(self, state) -> Tuple[int, int]:
        """
        Choose best move for current state.

        Applies epsilon-greedy strategy:
        - With probability epsilon: choose random legal move
        - With probability (1 - epsilon): choose MCTS best move

        Args:
            state: Current GameState

        Returns:
            Selected move as (row, col) tuple (1-based indexing)

        Raises:
            ValueError: If no legal moves available
        """
        legal_moves = state.legal_moves()

        if not legal_moves:
            raise ValueError("No legal moves available")

        # Special case: random difficulty or epsilon-random move
        if self.difficulty == "random" or random.random() < self.config.epsilon:
            return random.choice(legal_moves)

        # Use MCTS to find best move
        mcts_config = self.config.to_mcts_config()
        self.mcts = MCTS(mcts_config)

        best_move = self.mcts.search(state)

        # Store statistics for logging
        self._update_move_stats(state, best_move)

        return best_move

    def _update_move_stats(self, state, chosen_move: Tuple[int, int]):
        """
        Update internal statistics about last move.

        Args:
            state: GameState before move
            chosen_move: Move that was chosen
        """
        if self.mcts is None:
            self.last_move_stats = {
                "move": chosen_move,
                "mcts_used": False,
                "random": True
            }
            return

        move_stats = self.mcts.get_move_statistics()
        best_eval = self.mcts.get_best_move_eval()

        self.last_move_stats = {
            "move": chosen_move,
            "mcts_used": True,
            "random": False,
            "visit_counts": {str(k): v["visits"] for k, v in move_stats.items()},
            "evaluations": {str(k): v["win_rate"] for k, v in move_stats.items()},
            "best_eval": best_eval,
            "total_simulations": self.config.iterations,
            "exploration_constant": self.config.exploration_c
        }

    def get_move_stats(self) -> Optional[Dict[str, Any]]:
        """
        Get statistics about last move.

        Returns:
            Dictionary with move statistics, or None if no move made yet
        """
        return self.last_move_stats

    def get_visit_counts(self) -> Dict[Tuple[int, int], int]:
        """
        Get MCTS visit counts for each move from last search.

        Returns:
            Dictionary mapping moves to visit counts
        """
        if self.mcts is None or self.mcts.root is None:
            return {}

        return {
            move: child.visits
            for move, child in self.mcts.root.children.items()
        }

    def get_evaluation(self) -> float:
        """
        Get evaluation of position after last search.

        Returns:
            Win rate estimate (0.0 to 1.0), or 0.5 if no search performed
        """
        if self.mcts is None:
            return 0.5

        return self.mcts.get_best_move_eval()

    def get_config_info(self) -> Dict[str, Any]:
        """
        Get information about AI configuration.

        Returns:
            Dictionary with configuration details
        """
        return {
            "difficulty": self.difficulty,
            "description": describe_difficulty(self.difficulty),
            "iterations": self.config.iterations,
            "epsilon": self.config.epsilon,
            "exploration_c": self.config.exploration_c,
            "rollout_depth": self.config.rollout_depth
        }

    def __repr__(self) -> str:
        """String representation."""
        return f"TicTacToeAI(difficulty={self.difficulty}, epsilon={self.config.epsilon})"


def create_ai(difficulty: DifficultyLevel = "intermediate") -> TicTacToeAI:
    """
    Factory function to create AI player.

    Args:
        difficulty: Difficulty level

    Returns:
        TicTacToeAI instance
    """
    return TicTacToeAI(difficulty)
