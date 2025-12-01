"""
Logging Adapter for AI moves.

This module provides the interface between Student 2 (AI) and Student 3 (Database/Logging).

HOW IT WORKS:
-------------
1. Student 2 (AI) generates move data every time the AI makes a move
2. Student 2 calls log_move(move_data) to log it
3. The logging adapter forwards the data to Student 3's logging service
4. Student 3 saves it to their database

STUDENT 3 INTEGRATION:
----------------------
Student 3 needs to implement the LoggingService protocol (2 methods):
  - log_move(move_data: dict)      → Save one move
  - log_batch(moves_data: list)    → Save multiple moves

Then register it:
  from tictactoe.ai import set_logging_service
  set_logging_service(YourDatabaseService())

After that, all AI moves automatically get saved to Student 3's database!

DATA FORMAT:
------------
Each move_data dictionary contains:
  - game_id: Unique game identifier (UUID)
  - move_number: Move index 0-8
  - player: "X" or "O"
  - board_state: Complete game state as JSON
  - chosen_move: The move AI selected
  - mcts_eval: Position evaluation (0.0-1.0)
  - mcts_visit_counts: Search statistics
  - difficulty: AI level used
  - timestamp: UTC timestamp

EXAMPLE USAGE:
--------------
# Student 3 implements their service
class DatabaseService(LoggingService):
    def log_move(self, move_data: dict):
        # Save to database
        db.save(move_data)

    def log_batch(self, moves_data: list):
        # Batch save
        db.save_many(moves_data)

# Register it globally
set_logging_service(DatabaseService())

# Now all AI moves automatically log to database!
from tictactoe.ai import TicTacToeAI, log_move
ai = TicTacToeAI("expert")
move = ai.choose_move(game_state)
log_move({...})  # Automatically goes to Student 3's database
"""

from typing import Dict, Any, Optional, Protocol
from datetime import datetime, timezone


# ==============================================================================
# PROTOCOL DEFINITION (Interface for Student 3)
# ==============================================================================
class LoggingService(Protocol):
    """
    Protocol for logging service (THIS IS WHAT STUDENT 3 IMPLEMENTS).

    A Protocol is like an interface in other languages. It defines what methods
    a class must have, but doesn't implement them.

    Student 3 creates a class that implements these two methods, and Student 2's
    AI will automatically use it to log all moves.

    Required methods:
      1. log_move(move_data: dict) → Save one move
      2. log_batch(moves_data: list) → Save multiple moves in batch

    EXAMPLE:
    --------
    # Student 3's implementation
    class PostgresLoggingService(LoggingService):
        def log_move(self, move_data: dict):
            # Save to PostgreSQL database
            cursor.execute("INSERT INTO moves (...) VALUES (...)", move_data)

        def log_batch(self, moves_data: list):
            # Batch insert for better performance
            cursor.executemany("INSERT INTO moves (...) VALUES (...)", moves_data)
    """

    def log_move(self, move_data: Dict[str, Any]) -> None:
        """
        Log a single move to the database.

        This method is called every time the AI makes a move.
        Student 3 implements this to save the data to their database.

        Args:
            move_data: Dictionary containing all move information:
                      {
                          "game_id": "uuid-string",
                          "move_number": 0,
                          "player": "X",
                          "board_state": "{...json...}",
                          "chosen_move": (2, 2),
                          "mcts_eval": 0.75,
                          "timestamp": "2025-01-17T...",
                          ... (see module docstring for full format)
                      }

        Returns:
            None

        EXAMPLE:
        --------
        def log_move(self, move_data: dict):
            # Student 3's code to save to database
            conn.execute('''
                INSERT INTO game_moves (game_id, move_number, player, ...)
                VALUES (?, ?, ?, ...)
            ''', (move_data['game_id'], move_data['move_number'], ...))
        """
        ...  # Protocol methods use ... to show "implement this"

    def log_batch(self, moves_data: list[Dict[str, Any]]) -> None:
        """
        Log multiple moves in a single batch.

        This is used for self-play dataset generation where we generate
        thousands of games. Batch operations are more efficient than
        logging one move at a time.

        Args:
            moves_data: List of move dictionaries (same format as log_move)
                       Can be hundreds or thousands of moves

        Returns:
            None

        EXAMPLE:
        --------
        def log_batch(self, moves_data: list):
            # Student 3's code for batch insert
            conn.executemany('''
                INSERT INTO game_moves (...)
                VALUES (?, ?, ...)
            ''', [(m['game_id'], m['move_number'], ...) for m in moves_data])
        """
        ...  # Protocol methods use ... to show "implement this"


# ==============================================================================
# BUILT-IN LOGGING SERVICES (For development and testing)
# ==============================================================================

class ConsoleLoggingService:
    """
    Simple console-based logging service (for development/testing).

    This just prints moves to the console. Useful for:
    - Development: See what data is being logged
    - Debugging: Verify moves are being logged correctly

    This is the DEFAULT logging service if Student 3 doesn't register their own.

    EXAMPLE OUTPUT:
    ---------------
    [MOVE LOG] Game: abc-123, Move: 0, Player: X, Chosen: (2, 2)
    [MOVE LOG] Game: abc-123, Move: 1, Player: O, Chosen: (1, 1)
    """

    def log_move(self, move_data: Dict[str, Any]) -> None:
        """
        Print move to console.

        Args:
            move_data: Move information dictionary
        """
        # Print a one-line summary of the move
        print(f"[MOVE LOG] Game: {move_data.get('game_id', 'N/A')}, "
              f"Move: {move_data.get('move_number', 'N/A')}, "
              f"Player: {move_data.get('player', 'N/A')}, "
              f"Chosen: {move_data.get('chosen_move', 'N/A')}")

    def log_batch(self, moves_data: list[Dict[str, Any]]) -> None:
        """
        Print batch of moves to console.

        Args:
            moves_data: List of move dictionaries
        """
        print(f"[BATCH LOG] Logging {len(moves_data)} moves...")
        # Log each move individually
        for move_data in moves_data:
            self.log_move(move_data)


class InMemoryLoggingService:
    """
    In-memory logging service (for testing).

    Instead of saving to a database, this stores all moves in a Python list.
    Useful for:
    - Testing: Verify that logging is working without setting up a database
    - Demos: Generate dataset and inspect the data format
    - Student 3: Test your database code by first checking data with this

    EXAMPLE USAGE:
    --------------
    # Use in-memory service for testing
    test_service = InMemoryLoggingService()
    set_logging_service(test_service)

    # Generate some games
    from tictactoe.ai import generate_dataset
    logs = generate_dataset(num_games=10)

    # Inspect what was logged
    all_logs = test_service.get_logs()
    print(f"Total moves: {len(all_logs)}")
    print(f"First move: {all_logs[0]}")

    # Get logs for specific game
    game_logs = test_service.get_game_logs("some-game-id")
    """

    def __init__(self):
        """
        Initialize with empty list to store logs.

        The logs list will hold all move dictionaries.
        """
        self.logs: list[Dict[str, Any]] = []  # Empty list to start

    def log_move(self, move_data: Dict[str, Any]) -> None:
        """
        Store move in memory (append to list).

        Args:
            move_data: Move information dictionary
        """
        # Simply append the move data to our list
        self.logs.append(move_data)

    def log_batch(self, moves_data: list[Dict[str, Any]]) -> None:
        """
        Store batch of moves in memory.

        This is more efficient than calling log_move() many times.

        Args:
            moves_data: List of move dictionaries
        """
        # extend() adds all items from moves_data to our logs list
        # More efficient than: for move in moves_data: self.logs.append(move)
        self.logs.extend(moves_data)

    def get_logs(self) -> list[Dict[str, Any]]:
        """
        Get all logged moves.

        Returns:
            List of all move logs (all games)
        """
        return self.logs

    def clear(self):
        """
        Clear all logs (empty the list).

        Useful for testing multiple scenarios.
        """
        self.logs = []

    def get_game_logs(self, game_id: str) -> list[Dict[str, Any]]:
        """
        Get logs for a specific game only.

        This filters the logs to return only moves from one game.

        Args:
            game_id: Game identifier (UUID string)

        Returns:
            List of move logs for that game only

        EXAMPLE:
        --------
        # Get all moves from game "abc-123"
        game_moves = service.get_game_logs("abc-123")
        print(f"This game had {len(game_moves)} moves")
        """
        # List comprehension: filter logs where game_id matches
        return [log for log in self.logs if log.get('game_id') == game_id]


class LoggingAdapter:
    """
    Adapter for logging AI moves.

    Wraps logging service and provides convenient methods for AI system.
    """

    def __init__(self, service: Optional[LoggingService] = None):
        """
        Initialize logging adapter.

        Args:
            service: LoggingService implementation (defaults to ConsoleLoggingService)
        """
        self.service = service or ConsoleLoggingService()

    def log_ai_move(
        self,
        game_id: str,
        move_number: int,
        player: str,
        board_state: str,
        legal_moves: list,
        chosen_move: tuple,
        visit_counts: Optional[Dict] = None,
        search_depth: Optional[int] = None,
        mcts_eval: Optional[float] = None,
        **kwargs
    ) -> None:
        """
        Log an AI move with all relevant data.

        Args:
            game_id: Unique game identifier
            move_number: Sequential move number in game
            player: Player token ("X" or "O")
            board_state: Serialized board state (JSON)
            legal_moves: List of legal moves at this state
            chosen_move: Move that was chosen
            visit_counts: MCTS visit counts per move (optional)
            search_depth: MCTS search depth (optional)
            mcts_eval: MCTS evaluation of position (optional)
            **kwargs: Additional data to include
        """
        move_data = {
            "game_id": game_id,
            "move_number": move_number,
            "player": player,
            "board_state": board_state,
            "legal_moves": legal_moves,
            "chosen_move": chosen_move,
            "mcts_visit_counts": visit_counts,
            "mcts_search_depth": search_depth,
            "mcts_eval": mcts_eval,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **kwargs
        }

        self.service.log_move(move_data)

    def log_move_dict(self, move_data: Dict[str, Any]) -> None:
        """
        Log move from dictionary.

        Args:
            move_data: Complete move data dictionary
        """
        # Ensure timestamp exists
        if "timestamp" not in move_data:
            move_data["timestamp"] = datetime.now(timezone.utc).isoformat()

        self.service.log_move(move_data)

    def log_batch(self, moves_data: list[Dict[str, Any]]) -> None:
        """
        Log multiple moves in batch.

        Args:
            moves_data: List of move data dictionaries
        """
        # Ensure all moves have timestamps
        for move_data in moves_data:
            if "timestamp" not in move_data:
                move_data["timestamp"] = datetime.now(timezone.utc).isoformat()

        self.service.log_batch(moves_data)

    def set_service(self, service: LoggingService):
        """
        Replace logging service.

        Args:
            service: New LoggingService implementation
        """
        self.service = service


# ==============================================================================
# GLOBAL LOGGING ADAPTER (Singleton pattern)
# ==============================================================================
# We use a single global adapter so all parts of the AI can log to the same place.
# This is set once by Student 3 and used everywhere.

_global_adapter: Optional[LoggingAdapter] = None  # Starts as None (not created yet)


def get_logging_adapter() -> LoggingAdapter:
    """
    Get or create the global logging adapter (Singleton pattern).

    This ensures there's only ONE logging adapter for the entire application.
    First call creates it, subsequent calls return the same instance.

    Returns:
        Global LoggingAdapter instance

    HOW IT WORKS:
    -------------
    - First call: Creates new LoggingAdapter with ConsoleLoggingService
    - Subsequent calls: Returns the same adapter
    - After Student 3 calls set_logging_service(): Uses Student 3's service

    EXAMPLE:
    --------
    adapter1 = get_logging_adapter()
    adapter2 = get_logging_adapter()
    # adapter1 and adapter2 are THE SAME OBJECT
    """
    global _global_adapter  # Access the global variable

    # If adapter doesn't exist yet, create it
    if _global_adapter is None:
        _global_adapter = LoggingAdapter()  # Uses ConsoleLoggingService by default

    return _global_adapter


def set_logging_service(service: LoggingService):
    """
    Set Student 3's logging service as the global service.

    THIS IS THE MAIN FUNCTION STUDENT 3 CALLS to register their database service.

    After calling this once, ALL AI moves will automatically go to Student 3's database!

    Args:
        service: LoggingService implementation (Student 3's class)

    EXAMPLE:
    --------
    # Student 3's code (run once at app startup):
    from tictactoe.ai import set_logging_service
    from student3.database import PostgresLoggingService

    db_service = PostgresLoggingService("postgresql://localhost/tictactoe")
    set_logging_service(db_service)

    # Now all AI moves go to PostgreSQL database!
    # No other code changes needed - it's automatic!
    """
    # Get the global adapter
    adapter = get_logging_adapter()

    # Replace its service with Student 3's service
    adapter.set_service(service)


def log_move(move_data: Dict[str, Any]):
    """
    Log a single AI move (convenience function).

    This is what the AI system calls to log moves. It automatically uses
    whichever logging service is registered (console, in-memory, or Student 3's database).

    Args:
        move_data: Move data dictionary with all the move information

    EXAMPLE:
    --------
    # Student 2's AI code calls this after making a move:
    log_move({
        "game_id": "abc-123",
        "move_number": 0,
        "player": "X",
        "board_state": game_state.serialize(),
        "chosen_move": (2, 2),
        "mcts_eval": 0.75,
        "difficulty": "expert"
    })

    # This automatically goes to:
    # - Console (default)
    # - Student 3's database (if they registered their service)
    # - In-memory list (if using InMemoryLoggingService for testing)
    """
    # Get the global adapter and log the move
    adapter = get_logging_adapter()
    adapter.log_move_dict(move_data)  # This adds timestamp if missing
