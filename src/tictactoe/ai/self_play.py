"""
Self-Play System for TicTacToe AI.

Generates training datasets by having AI players compete against each other.
Produces detailed logs for each move including MCTS evaluations.
Automatically logs all moves to the configured logging service.
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
import uuid

from ..engine import GameState
from .ai_player import TicTacToeAI
from .difficulty import DifficultyLevel
from ..data.logging_adapter import log_move


class SelfPlayGame:
    """
    Manages a single self-play game between two AI players.

    Tracks all moves and generates detailed logs for dataset creation.
    """

    def __init__(
        self,
        ai_x: TicTacToeAI,
        ai_o: TicTacToeAI,
        game_id: Optional[str] = None
    ):
        """
        Initialize self-play game.

        Args:
            ai_x: AI player for X
            ai_o: AI player for O
            game_id: Optional game ID (generated if not provided)
        """
        self.ai_x = ai_x
        self.ai_o = ai_o
        self.game_id = game_id or str(uuid.uuid4())
        self.state = GameState()
        self.move_logs: List[Dict[str, Any]] = []

    def play_game(self) -> Tuple[GameState, List[Dict[str, Any]]]:
        """
        Play complete game between two AIs.

        Automatically logs each move to the configured logging service.

        Returns:
            Tuple of (final_state, move_logs)
        """
        # Record game start time
        start_time = datetime.now(timezone.utc)

        # Log game start
        game_start_log = {
            "game_id": self.game_id,
            "event_type": "game_start",
            "start_time": start_time.isoformat(),
            "ai_x_difficulty": self.ai_x.difficulty,
            "ai_o_difficulty": self.ai_o.difficulty,
            "timestamp": start_time.isoformat()
        }
        log_move(game_start_log)

        move_number = 0

        while self.state.game_status == "ongoing":
            # Get current AI
            current_ai = self.ai_x if self.state.current_player == "X" else self.ai_o

            # Record move start time
            move_start_time = datetime.now(timezone.utc)

            # Choose move
            move = current_ai.choose_move(self.state)

            # Calculate move time in milliseconds
            move_end_time = datetime.now(timezone.utc)
            move_time_ms = int((move_end_time - move_start_time).total_seconds() * 1000)

            # Log move details BEFORE applying
            move_log = self._create_move_log(move_number, move, current_ai, move_time_ms)
            self.move_logs.append(move_log)

            # Send move to logging service for persistent storage
            log_move(move_log)

            # Apply move
            self.state = self.state.make_move(move[0], move[1])
            move_number += 1

        # Record game end time
        end_time = datetime.now(timezone.utc)
        duration = (end_time - start_time).total_seconds()

        # Log game end
        game_end_log = {
            "game_id": self.game_id,
            "event_type": "game_end",
            "end_time": end_time.isoformat(),
            "game_status": self.state.game_status,
            "winner": self.state.winner,
            "duration_seconds": duration,
            "total_moves": move_number,
            "final_board_state": self.state.serialize(),
            "timestamp": end_time.isoformat()
        }
        log_move(game_end_log)

        return self.state, self.move_logs

    def _create_move_log(
        self,
        move_number: int,
        chosen_move: Tuple[int, int],
        ai: TicTacToeAI,
        move_time_ms: int
    ) -> Dict[str, Any]:
        """
        Create detailed log entry for a move.

        Args:
            move_number: Sequential move number
            chosen_move: Move that was chosen
            ai: AI that made the move
            move_time_ms: Time taken for this move in milliseconds

        Returns:
            Dictionary with move details for logging
        """
        # Get legal moves and visit counts
        legal_moves = self.state.legal_moves()
        visit_counts = ai.get_visit_counts()
        evaluation = ai.get_evaluation()

        log_entry = {
            "game_id": self.game_id,
            "move_number": move_number,
            "player": self.state.current_player,
            "board_state": self.state.serialize(),  # Full state as JSON
            "legal_moves": legal_moves,
            "chosen_move": chosen_move,
            "mcts_visit_counts": {str(k): v for k, v in visit_counts.items()},
            "mcts_search_depth": ai.config.rollout_depth,
            "mcts_eval": evaluation,
            "mcts_iterations": ai.config.iterations,
            "difficulty": ai.difficulty,
            "move_time_ms": move_time_ms,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        return log_entry


class SelfPlayManager:
    """
    Manages multiple self-play games for dataset generation.

    Coordinates AI players and collects logs across many games.
    """

    def __init__(
        self,
        difficulty_x: DifficultyLevel = "expert",
        difficulty_o: DifficultyLevel = "expert"
    ):
        """
        Initialize self-play manager.

        Args:
            difficulty_x: Difficulty for X player
            difficulty_o: Difficulty for O player
        """
        self.difficulty_x = difficulty_x
        self.difficulty_o = difficulty_o
        self.games_played = 0
        self.all_logs: List[Dict[str, Any]] = []

    def generate_games(
        self,
        num_games: int,
        progress_callback: Optional[callable] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate multiple self-play games.

        Args:
            num_games: Number of games to generate
            progress_callback: Optional callback(current, total) for progress tracking

        Returns:
            List of all move logs from all games
        """
        game_logs = []

        for i in range(num_games):
            # Create AI players
            ai_x = TicTacToeAI(self.difficulty_x)
            ai_o = TicTacToeAI(self.difficulty_o)

            # Play game
            game = SelfPlayGame(ai_x, ai_o)
            final_state, move_logs = game.play_game()

            # Add final game result to each log entry
            for log in move_logs:
                log["game_result"] = final_state.game_status
                log["game_winner"] = final_state.winner

            game_logs.extend(move_logs)
            self.games_played += 1

            # Progress callback
            if progress_callback:
                progress_callback(i + 1, num_games)

        self.all_logs.extend(game_logs)
        return game_logs

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about generated games.

        Returns:
            Dictionary with game generation statistics
        """
        if not self.all_logs:
            return {
                "games_played": 0,
                "total_moves": 0,
                "x_wins": 0,
                "o_wins": 0,
                "draws": 0
            }

        # Count results
        game_results = {}
        for log in self.all_logs:
            game_id = log["game_id"]
            if game_id not in game_results:
                game_results[game_id] = {
                    "result": log.get("game_result"),
                    "winner": log.get("game_winner")
                }

        x_wins = sum(1 for r in game_results.values() if r["winner"] == "X")
        o_wins = sum(1 for r in game_results.values() if r["winner"] == "O")
        draws = sum(1 for r in game_results.values() if r["result"] == "draw")

        return {
            "games_played": len(game_results),
            "total_moves": len(self.all_logs),
            "x_wins": x_wins,
            "o_wins": o_wins,
            "draws": draws,
            "avg_moves_per_game": len(self.all_logs) / len(game_results) if game_results else 0
        }

    def clear_logs(self):
        """Clear all stored logs."""
        self.all_logs = []
        self.games_played = 0


def self_play(
    ai1_difficulty: DifficultyLevel = "expert",
    ai2_difficulty: DifficultyLevel = "expert",
    num_games: int = 100
) -> List[Dict[str, Any]]:
    """
    Convenience function to generate self-play games.

    Args:
        ai1_difficulty: Difficulty for first AI (X)
        ai2_difficulty: Difficulty for second AI (O)
        num_games: Number of games to generate

    Returns:
        List of move logs from all games
    """
    manager = SelfPlayManager(ai1_difficulty, ai2_difficulty)
    return manager.generate_games(num_games)


def generate_dataset(
    num_games: int = 100,
    difficulty: DifficultyLevel = "expert",
    progress_callback: Optional[callable] = None
) -> List[Dict[str, Any]]:
    """
    Generate training dataset using expert AI self-play.

    Args:
        num_games: Number of games to generate
        difficulty: AI difficulty to use (default: expert)
        progress_callback: Optional callback for progress updates

    Returns:
        List of move logs suitable for ML training
    """
    print(f"Generating dataset with {num_games} games at {difficulty} difficulty...")

    manager = SelfPlayManager(difficulty, difficulty)
    logs = manager.generate_games(num_games, progress_callback)

    stats = manager.get_statistics()
    print(f"\nDataset generation complete!")
    print(f"Games: {stats['games_played']}")
    print(f"Total moves: {stats['total_moves']}")
    print(f"X wins: {stats['x_wins']}, O wins: {stats['o_wins']}, Draws: {stats['draws']}")

    return logs
