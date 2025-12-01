"""
TicTacToe Data Module

This module handles data persistence and logging for the TicTacToe game.
It provides interfaces for logging AI moves and storing game data.

Main Components:
    - LoggingService: Protocol for implementing logging backends
    - LoggingAdapter: Adapter for AI move logging
    - PostgresLoggingService: PostgreSQL implementation
    - InMemoryLoggingService: In-memory storage for testing
    - ConsoleLoggingService: Console output for debugging

Example Usage:
    >>> from tictactoe.data import set_logging_service, PostgresLoggingService
    >>>
    >>> # Set up database logging
    >>> db_service = PostgresLoggingService(
    ...     dbname="tictactoe",
    ...     user="user",
    ...     password="pass"
    ... )
    >>> set_logging_service(db_service)
    >>>
    >>> # Now all AI moves are automatically logged to the database
"""

from .logging_adapter import (
    LoggingAdapter,
    LoggingService,
    ConsoleLoggingService,
    InMemoryLoggingService,
    get_logging_adapter,
    set_logging_service,
    log_move
)

# PostgresLoggingService requires psycopg2, make it optional
try:
    from .postgres_logging_service import PostgresLoggingService
    _HAS_POSTGRES = True
except ImportError:
    PostgresLoggingService = None
    _HAS_POSTGRES = False

__all__ = [
    # Logging Protocol & Adapter
    "LoggingAdapter",
    "LoggingService",
    "ConsoleLoggingService",
    "InMemoryLoggingService",
    "get_logging_adapter",
    "set_logging_service",
    "log_move",

    # Database Implementations (optional)
    "PostgresLoggingService",
]
