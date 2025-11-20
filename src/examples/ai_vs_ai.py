"""
AI vs AI TicTacToe Match

This script allows two AI players with different difficulty levels to play against each other.
It includes comprehensive logging of each move and game statistics.

Usage:
    python ai_vs_ai.py
"""

from tictactoe import GameState
from tictactoe.ai import (
    TicTacToeAI,
    InMemoryLoggingService,
    set_logging_service,
    log_move
)
import uuid
from datetime import datetime
from typing import Dict, Any, List


class AIvsAIGame:
    """
    Manages a game between two AI players with detailed logging.
    """

    def __init__(
        self,
        player1_difficulty: str = "intermediate",
        player2_difficulty: str = "expert"
    ):
        """
        Initialize AI vs AI game.

        Args:
            player1_difficulty: Difficulty for Player 1 (X)
                Options: "random", "beginner", "intermediate", "advanced", "expert"
            player2_difficulty: Difficulty for Player 2 (O)
                Options: "random", "beginner", "intermediate", "advanced", "expert"
        """
        self.player1_difficulty = player1_difficulty
        self.player2_difficulty = player2_difficulty

        self.player1_ai = TicTacToeAI(player1_difficulty)
        self.player2_ai = TicTacToeAI(player2_difficulty)

        self.game_id = str(uuid.uuid4())
        self.move_log: List[Dict[str, Any]] = []

        # Set up logging service
        self.logging_service = InMemoryLoggingService()
        set_logging_service(self.logging_service)

    def play_game(self, verbose: bool = True) -> Dict[str, Any]:
        """
        Play a complete game between the two AIs.

        Args:
            verbose: If True, print game progress to console

        Returns:
            Dictionary containing game results and statistics
        """
        state = GameState()
        move_number = 0

        if verbose:
            print("=" * 70)
            print("AI vs AI TicTacToe Match")
            print("=" * 70)
            print(f"Game ID: {self.game_id}")
            print(f"Player 1 (X): {self.player1_difficulty.upper()}")
            print(f"Player 2 (O): {self.player2_difficulty.upper()}")
            print("=" * 70)
            print()

        # Play until game ends
        while state.game_status == "ongoing":
            current_ai = self.player1_ai if state.current_player == 'X' else self.player2_ai
            current_difficulty = self.player1_difficulty if state.current_player == 'X' else self.player2_difficulty

            if verbose:
                print(f"--- Move {move_number + 1} ---")
                print(f"Current Player: {state.current_player} ({current_difficulty})")
                print()
                print(state.to_string_board())
                print()

            # AI chooses move
            move = current_ai.choose_move(state)

            if verbose:
                print(f"Move chosen: ({move[0]}, {move[1]})")

            # Log the move
            move_data = {
                "game_id": self.game_id,
                "move_number": move_number,
                "player": state.current_player,
                "player_difficulty": current_difficulty,
                "board_state": state.serialize(),
                "legal_moves": state.legal_moves(),
                "chosen_move": move,
                "mcts_visit_counts": current_ai.get_visit_counts(),
                "mcts_eval": current_ai.get_evaluation(),
                "mcts_config": current_ai.get_config_info(),
                "timestamp": datetime.utcnow().isoformat()
            }

            log_move(move_data)
            self.move_log.append(move_data)

            if verbose:
                print(f"Evaluation: {current_ai.get_evaluation():.3f}")
                print()

            # Make the move
            state = state.make_move(move[0], move[1])
            move_number += 1

        # Game ended
        winner = state.winner

        if verbose:
            print("=" * 70)
            print("GAME OVER")
            print("=" * 70)
            print()
            print("Final Board:")
            print(state.to_string_board())
            print()

            if winner:
                winner_difficulty = self.player1_difficulty if winner == 'X' else self.player2_difficulty
                print(f"Winner: {winner} ({winner_difficulty.upper()})")
            else:
                print("Result: DRAW")

            print(f"Total Moves: {move_number}")
            print()

        # Compile game results
        result = {
            "game_id": self.game_id,
            "player1_difficulty": self.player1_difficulty,
            "player2_difficulty": self.player2_difficulty,
            "winner": winner,
            "total_moves": move_number,
            "moves": self.move_log,
            "final_board": state.serialize()
        }

        return result

    def print_move_statistics(self):
        """
        Print detailed statistics about the moves made during the game.
        """
        if not self.move_log:
            print("No moves to analyze yet.")
            return

        print("=" * 70)
        print("MOVE STATISTICS")
        print("=" * 70)
        print()

        x_moves = [m for m in self.move_log if m["player"] == "X"]
        o_moves = [m for m in self.move_log if m["player"] == "O"]

        print(f"Player X ({self.player1_difficulty}):")
        print(f"  Total moves: {len(x_moves)}")
        if x_moves:
            avg_eval = sum(m["mcts_eval"] for m in x_moves) / len(x_moves)
            print(f"  Average evaluation: {avg_eval:.3f}")
        print()

        print(f"Player O ({self.player2_difficulty}):")
        print(f"  Total moves: {len(o_moves)}")
        if o_moves:
            avg_eval = sum(m["mcts_eval"] for m in o_moves) / len(o_moves)
            print(f"  Average evaluation: {avg_eval:.3f}")
        print()

        print("Move-by-move analysis:")
        for i, move in enumerate(self.move_log):
            print(f"  Move {i+1}: {move['player']} → ({move['chosen_move'][0]}, {move['chosen_move'][1]}) "
                  f"[eval: {move['mcts_eval']:.3f}]")
        print()


def play_multiple_games(
    player1_difficulty: str,
    player2_difficulty: str,
    num_games: int = 5,
    verbose: bool = False
) -> Dict[str, Any]:
    """
    Play multiple games between two AIs and aggregate statistics.

    Args:
        player1_difficulty: Difficulty for Player 1 (X)
        player2_difficulty: Difficulty for Player 2 (O)
        num_games: Number of games to play
        verbose: If True, print each game

    Returns:
        Dictionary with aggregated statistics
    """
    results = {
        "player1_difficulty": player1_difficulty,
        "player2_difficulty": player2_difficulty,
        "num_games": num_games,
        "x_wins": 0,
        "o_wins": 0,
        "draws": 0,
        "games": []
    }

    print("=" * 70)
    print(f"Playing {num_games} games: {player1_difficulty.upper()} vs {player2_difficulty.upper()}")
    print("=" * 70)
    print()

    for i in range(num_games):
        print(f"Game {i+1}/{num_games}...")

        game = AIvsAIGame(player1_difficulty, player2_difficulty)
        result = game.play_game(verbose=verbose)

        results["games"].append(result)

        if result["winner"] == "X":
            results["x_wins"] += 1
        elif result["winner"] == "O":
            results["o_wins"] += 1
        else:
            results["draws"] += 1

        if not verbose:
            winner_str = result["winner"] if result["winner"] else "DRAW"
            print(f"  Result: {winner_str} (Moves: {result['total_moves']})")
        print()

    # Print summary
    print("=" * 70)
    print("MATCH SUMMARY")
    print("=" * 70)
    print()
    print(f"Player 1 (X - {player1_difficulty.upper()}): {results['x_wins']} wins")
    print(f"Player 2 (O - {player2_difficulty.upper()}): {results['o_wins']} wins")
    print(f"Draws: {results['draws']}")
    print()

    if results['x_wins'] > results['o_wins']:
        print(f"Winner: Player 1 ({player1_difficulty.upper()})")
    elif results['o_wins'] > results['x_wins']:
        print(f"Winner: Player 2 ({player2_difficulty.upper()})")
    else:
        print("Overall Result: TIE")
    print()

    # Calculate average moves per game
    avg_moves = sum(g["total_moves"] for g in results["games"]) / num_games
    print(f"Average moves per game: {avg_moves:.1f}")
    print()

    return results


def main():
    """
    Main function - Run AI vs AI demonstrations.
    """
    print("\n")
    print("╔══════════════════════════════════════════════════════════════════════╗")
    print("║                    AI vs AI TicTacToe Match                          ║")
    print("╚══════════════════════════════════════════════════════════════════════╝")
    print()

    # Configuration
    PLAYER_1_DIFFICULTY = "intermediate"  # Change this!
    PLAYER_2_DIFFICULTY = "expert"        # Change this!

    # Available difficulties: "random", "beginner", "intermediate", "advanced", "expert"

    print("Configuration:")
    print(f"  Player 1 (X): {PLAYER_1_DIFFICULTY}")
    print(f"  Player 2 (O): {PLAYER_2_DIFFICULTY}")
    print()
    input("Press Enter to start...")
    print()

    # Single game with verbose output
    print("\n[SINGLE GAME - DETAILED]")
    print()
    game = AIvsAIGame(PLAYER_1_DIFFICULTY, PLAYER_2_DIFFICULTY)
    result = game.play_game(verbose=True)
    game.print_move_statistics()

    # Multiple games
    print("\n[MULTIPLE GAMES - SUMMARY]")
    print()
    play_multiple_games(
        PLAYER_1_DIFFICULTY,
        PLAYER_2_DIFFICULTY,
        num_games=5,
        verbose=False
    )

    print("=" * 70)
    print("All games completed!")
    print("=" * 70)
    print()


if __name__ == "__main__":
    main()