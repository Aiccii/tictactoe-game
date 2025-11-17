"""
TicTacToe Engine - Immutable game state with 1-based indexing.

This package provides a robust TicTacToe game engine with:
- Immutable GameState using dataclasses
- 1-based indexing for user-friendly API (1..3)
- Full type hints
- JSON serialization
- Comprehensive validation

Example:
    >>> from tictactoe import GameState
    >>> game = GameState()
    >>> game = game.make_move(1, 1)  # X at top-left
    >>> game = game.make_move(2, 2)  # O at center
    >>> print(game.to_string_board())
"""

from .engine import GameState

__version__ = "1.0.0"
__all__ = ["GameState"]