"""
Idiomatic Python TicTacToe engine using dataclasses and type hints.
Immutable GameState with functional approach.

PUBLIC API USES 1-BASED INDEXING (1..3 for rows and columns).
Internal representation uses 0-based indexing (0..2) with conversion at boundaries.
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional, Literal
import json


@dataclass(frozen=True)
class GameState:
    """
    Immutable game state for TicTacToe.

    PUBLIC API USES 1-BASED INDEXING: All row/col parameters and return values use 1..3.

    Attributes:
        board_state: 3x3 board with " ", "X", or "O" (internal 0-based storage)
        current_player: Current player's token ("X" or "O")
        turn_number: Number of moves made (0-9)
        move_history: List of (row, col, player) tuples with 1-BASED coordinates
        game_status: Current game status
        winner: Winner token if game is won, None otherwise
    """
    board_state: Tuple[Tuple[str, str, str], ...] = (
        (" ", " ", " "),
        (" ", " ", " "),
        (" ", " ", " ")
    )
    current_player: Literal["X", "O"] = "X"
    turn_number: int = 0
    move_history: Tuple[Tuple[int, int, str], ...] = ()  # 1-based coordinates
    game_status: Literal["ongoing", "win", "draw"] = "ongoing"
    winner: Optional[str] = None

    def __post_init__(self):
        """Validate the game state."""
        if len(self.board_state) != 3 or any(len(row) != 3 for row in self.board_state):
            raise ValueError("Board must be 3x3")

        for row in self.board_state:
            for cell in row:
                if cell not in (" ", "X", "O"):
                    raise ValueError(f"Invalid cell value: {cell}")

        if self.current_player not in ("X", "O"):
            raise ValueError(f"Invalid player: {self.current_player}")

        if not 0 <= self.turn_number <= 9:
            raise ValueError(f"Invalid turn number: {self.turn_number}")

        # Validate move_history contains 1-based coordinates
        for move in self.move_history:
            if len(move) != 3:
                raise ValueError(f"Invalid move history entry: {move}")
            row, col, player = move
            if not (1 <= row <= 3 and 1 <= col <= 3):
                raise ValueError(f"Move history must contain 1-based coordinates (1..3): {move}")
            if player not in ("X", "O"):
                raise ValueError(f"Invalid player in move history: {player}")

    def legal_moves(self) -> List[Tuple[int, int]]:
        """
        Get all legal moves for the current state.

        Returns:
            List of (row, col) tuples representing empty cells.
            COORDINATES ARE 1-BASED (1..3).
        """
        if self.game_status != "ongoing":
            return []

        moves = []
        for row in range(3):
            for col in range(3):
                if self.board_state[row][col] == " ":
                    # Convert internal 0-based to external 1-based
                    moves.append((row + 1, col + 1))
        return moves

    def make_move(self, row: int, col: int) -> "GameState":
        """
        Create a new GameState with the move applied.

        Args:
            row: Row index (1-BASED: 1..3)
            col: Column index (1-BASED: 1..3)

        Returns:
            New GameState with the move applied

        Raises:
            ValueError: If move is invalid
        """
        # Validate 1-based input
        if not (1 <= row <= 3 and 1 <= col <= 3):
            raise ValueError(f"Move out of bounds: ({row}, {col}). Valid range is 1..3 for both row and col.")

        if self.game_status != "ongoing":
            raise ValueError(f"Game is already over with status: {self.game_status}")

        # Convert 1-based to 0-based for internal access
        internal_row = row - 1
        internal_col = col - 1

        if self.board_state[internal_row][internal_col] != " ":
            raise ValueError(
                f"Cell ({row}, {col}) is already occupied by '{self.board_state[internal_row][internal_col]}'")

        # Create new board with move applied (using internal 0-based indices)
        new_board = [list(r) for r in self.board_state]
        new_board[internal_row][internal_col] = self.current_player
        new_board_tuple = tuple(tuple(r) for r in new_board)

        # Update move history with 1-BASED coordinates
        new_move_history = self.move_history + ((row, col, self.current_player),)

        # Determine next player
        next_player = "O" if self.current_player == "X" else "X"

        # Create temporary state to check win condition
        temp_state = GameState(
            board_state=new_board_tuple,
            current_player=self.current_player,  # Keep current for winner check
            turn_number=self.turn_number + 1,
            move_history=new_move_history,
            game_status="ongoing",
            winner=None
        )

        # Check game status
        if temp_state._has_winner():
            return GameState(
                board_state=new_board_tuple,
                current_player=self.current_player,  # Winner remains current
                turn_number=self.turn_number + 1,
                move_history=new_move_history,
                game_status="win",
                winner=self.current_player
            )
        elif temp_state._is_full():
            return GameState(
                board_state=new_board_tuple,
                current_player=next_player,
                turn_number=self.turn_number + 1,
                move_history=new_move_history,
                game_status="draw",
                winner=None
            )
        else:
            return GameState(
                board_state=new_board_tuple,
                current_player=next_player,
                turn_number=self.turn_number + 1,
                move_history=new_move_history,
                game_status="ongoing",
                winner=None
            )

    def _has_winner(self) -> bool:
        """
        Check if current board has a winner.
        Internal method using 0-based indexing.
        """
        # Check rows
        for row in range(3):
            if self._is_row_win(row):
                return True

        # Check columns
        for col in range(3):
            if self._is_col_win(col):
                return True

        # Check diagonals
        if self._is_diag1_win() or self._is_diag2_win():
            return True

        return False

    def _is_row_win(self, row: int) -> bool:
        """
        Check if specified row has three in a row.
        Internal method using 0-based indexing.
        """
        return (self.board_state[row][0] != " " and
                self.board_state[row][0] == self.board_state[row][1] == self.board_state[row][2])

    def _is_col_win(self, col: int) -> bool:
        """
        Check if specified column has three in a row.
        Internal method using 0-based indexing.
        """
        return (self.board_state[0][col] != " " and
                self.board_state[0][col] == self.board_state[1][col] == self.board_state[2][col])

    def _is_diag1_win(self) -> bool:
        """
        Check main diagonal (top-left to bottom-right).
        Internal method using 0-based indexing.
        """
        return (self.board_state[0][0] != " " and
                self.board_state[0][0] == self.board_state[1][1] == self.board_state[2][2])

    def _is_diag2_win(self) -> bool:
        """
        Check anti-diagonal (top-right to bottom-left).
        Internal method using 0-based indexing.
        """
        return (self.board_state[0][2] != " " and
                self.board_state[0][2] == self.board_state[1][1] == self.board_state[2][0])

    def _is_full(self) -> bool:
        """
        Check if board has no empty spaces.
        Internal method using 0-based indexing.
        """
        for row in self.board_state:
            for cell in row:
                if cell == " ":
                    return False
        return True

    def serialize(self) -> str:
        """
        Serialize game state to JSON string.

        Move history is stored with 1-BASED coordinates.

        Returns:
            JSON string representation
        """
        data = {
            "board_state": [list(row) for row in self.board_state],
            "current_player": self.current_player,
            "turn_number": self.turn_number,
            "move_history": [list(move) for move in self.move_history],  # 1-based
            "game_status": self.game_status,
            "winner": self.winner
        }
        return json.dumps(data, separators=(',', ':'))

    @classmethod
    def deserialize(cls, json_str: str) -> "GameState":
        """
        Deserialize game state from JSON string.

        Move history is expected to contain 1-BASED coordinates.

        Args:
            json_str: JSON string representation

        Returns:
            GameState instance

        Raises:
            ValueError: If JSON is invalid or contains invalid data
        """
        try:
            data = json.loads(json_str)

            return cls(
                board_state=tuple(tuple(row) for row in data["board_state"]),
                current_player=data["current_player"],
                turn_number=data["turn_number"],
                move_history=tuple(tuple(move) for move in data["move_history"]),  # 1-based
                game_status=data["game_status"],
                winner=data["winner"]
            )
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            raise ValueError(f"Invalid serialized game state: {e}")

    def to_string_board(self) -> str:
        """
        Create a string representation of the board with 1-based row/col labels.

        Returns:
            Multi-line string showing the board with labels
        """
        lines = []
        lines.append("  1 2 3")  # Column headers (1-based)
        for i, row in enumerate(self.board_state):
            row_display = "|".join(row)
            lines.append(f"{i + 1} {row_display}")  # Row label (1-based)
            if i < 2:
                lines.append("  -+-+-")
        return "\n".join(lines)

    def __str__(self) -> str:
        """String representation of game state."""
        return (f"GameState(turn={self.turn_number}, player={self.current_player}, "
                f"status={self.game_status}, winner={self.winner})")

    def __repr__(self) -> str:
        """Detailed representation."""
        return (f"GameState(board_state={self.board_state}, "
                f"current_player={self.current_player}, "
                f"turn_number={self.turn_number}, "
                f"move_history={self.move_history}, "
                f"game_status={self.game_status}, "
                f"winner={self.winner})")