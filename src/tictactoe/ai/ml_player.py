from __future__ import annotations

from typing import List, Tuple, Dict, Any, Optional
import requests

from .difficulty import DifficultyLevel


class MLServiceError(Exception):
    """Exception raised when ML service call fails."""
    pass


class MLPlayer:
    """
    AI Player that uses an external ML service for move prediction.

    This player calls a FastAPI ML service to get move predictions
    based on a trained neural network model.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        timeout: float = 5.0
    ):
        """
        Initialize ML player.

        Args:
            base_url: Base URL of the ML service (default: localhost:8000)
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.last_move_stats: Optional[Dict[str, Any]] = None

    def _board_to_list(self, state) -> List[List[str]]:
        """
        Convert GameState board to list format expected by ML API.

        Args:
            state: GameState object

        Returns:
            3x3 list of strings ("X", "O", or " ")
        """
        # board_state is a tuple of tuples, convert to list of lists
        return [list(row) for row in state.board_state]

    def health_check(self) -> bool:
        """
        Check if ML service is available.

        Returns:
            True if service is healthy, False otherwise
        """
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=self.timeout
            )
            return response.status_code == 200
        except requests.RequestException:
            return False

    def choose_move(self, state) -> Tuple[int, int]:
        """
        Choose best move using ML model prediction.

        Args:
            state: Current GameState

        Returns:
            Selected move as (row, col) tuple (1-based indexing)

        Raises:
            MLServiceError: If ML service call fails
            ValueError: If no legal moves available
        """
        legal_moves = state.legal_moves()

        if not legal_moves:
            raise ValueError("No legal moves available")

        board = self._board_to_list(state)

        try:
            response = requests.post(
                f"{self.base_url}/predict_move",
                json={"board": board},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()

            # API returns 0-indexed, convert to 1-indexed
            # ML service returns move_row/move_col (not row/col)
            row = data["move_row"] + 1
            col = data["move_col"] + 1

            # Store stats
            self.last_move_stats = {
                "move": (row, col),
                "ml_response": data,
                "board_sent": board
            }

            # Validate move is legal
            if (row, col) not in legal_moves:
                raise MLServiceError(
                    f"ML service returned illegal move ({row}, {col})"
                )

            return (row, col)

        except requests.RequestException as e:
            raise MLServiceError(f"ML service request failed: {e}")

    def get_evaluation(self, state) -> float:
        """
        Get position evaluation from ML model.

        Args:
            state: Current GameState

        Returns:
            Position value (0.0 to 1.0)

        Raises:
            MLServiceError: If ML service call fails
        """
        board = self._board_to_list(state)

        try:
            response = requests.post(
                f"{self.base_url}/evaluate_position",
                json={"board": board},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()

            return data["value"]

        except requests.RequestException as e:
            raise MLServiceError(f"ML service request failed: {e}")

    def get_move_stats(self) -> Optional[Dict[str, Any]]:
        """
        Get statistics about last move.

        Returns:
            Dictionary with move statistics, or None if no move made yet
        """
        return self.last_move_stats

    def get_config_info(self) -> Dict[str, Any]:
        """
        Get information about ML player configuration.

        Returns:
            Dictionary with configuration details
        """
        return {
            "type": "ml",
            "base_url": self.base_url,
            "timeout": self.timeout,
            "description": "ML-based player using neural network predictions"
        }

    def __repr__(self) -> str:
        """String representation."""
        return f"MLPlayer(base_url={self.base_url})"


def create_ml_player(
    base_url: str = "http://localhost:8000",
    timeout: float = 5.0
) -> MLPlayer:
    """
    Factory function to create ML player.

    Args:
        base_url: Base URL of the ML service
        timeout: Request timeout in seconds

    Returns:
        MLPlayer instance
    """
    return MLPlayer(base_url=base_url, timeout=timeout)
