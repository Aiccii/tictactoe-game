"""
TicTacToe AI Module

This module provides complete AI player functionality including:
- MCTS (Monte Carlo Tree Search) algorithm
- Multiple difficulty levels
- Dynamic difficulty adjustment
- Self-play for dataset generation
- Move logging for analysis

Main Components:
    - TicTacToeAI: Main AI player class
    - MCTS: Core search algorithm
    - DifficultyManager: Dynamic difficulty adjustment
    - SelfPlayManager: Dataset generation
    - LoggingAdapter: Move logging interface

Example Usage:
    >>> from tictactoe.ai import TicTacToeAI
    >>> from tictactoe import GameState
    >>>
    >>> # Create AI player
    >>> ai = TicTacToeAI(difficulty="intermediate")
    >>>
    >>> # Get move for current state
    >>> state = GameState()
    >>> move = ai.choose_move(state)
    >>>
    >>> # Generate training dataset
    >>> from tictactoe.ai import generate_dataset
    >>> logs = generate_dataset(num_games=1000)
"""

from .mcts import MCTS, MCTSConfig, MCTSNode
from .difficulty import (
    DifficultyLevel,
    DifficultyConfig,
    DIFFICULTIES,
    get_difficulty_config,
    get_next_level,
    describe_difficulty
)
from .ai_player import TicTacToeAI, create_ai
from .ml_player import MLPlayer, MLServiceError, create_ml_player
from .difficulty_manager import (
    DifficultyManager,
    PlayerStats,
    get_global_manager,
    set_global_manager
)
from .self_play import (
    SelfPlayGame,
    SelfPlayManager,
    self_play,
    generate_dataset
)
# Re-export from data module for backward compatibility
from tictactoe.data import (
    LoggingAdapter,
    LoggingService,
    ConsoleLoggingService,
    InMemoryLoggingService,
    get_logging_adapter,
    set_logging_service,
    log_move
)

__all__ = [
    # Core MCTS
    "MCTS",
    "MCTSConfig",
    "MCTSNode",

    # Difficulty
    "DifficultyLevel",
    "DifficultyConfig",
    "DIFFICULTIES",
    "get_difficulty_config",
    "get_next_level",
    "describe_difficulty",

    # AI Player
    "TicTacToeAI",
    "create_ai",

    # ML Player
    "MLPlayer",
    "MLServiceError",
    "create_ml_player",

    # Difficulty Management
    "DifficultyManager",
    "PlayerStats",
    "get_global_manager",
    "set_global_manager",

    # Self-Play
    "SelfPlayGame",
    "SelfPlayManager",
    "self_play",
    "generate_dataset",

    # Logging
    "LoggingAdapter",
    "LoggingService",
    "ConsoleLoggingService",
    "InMemoryLoggingService",
    "get_logging_adapter",
    "set_logging_service",
    "log_move",
]

__version__ = "1.0.0"
