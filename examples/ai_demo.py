"""
AI Player Demo - Showcasing all AI features.

This script demonstrates:
1. AI vs AI games at different difficulty levels
2. Human vs AI with dynamic difficulty
3. Self-play dataset generation
4. Move logging and statistics
"""

from tictactoe import GameState
from tictactoe.ai import (
    TicTacToeAI,
    DifficultyManager,
    PlayerStats,
    SelfPlayManager,
    InMemoryLoggingService
)


def print_separator(title=""):
    """Print section separator."""
    if title:
        print(f"\n{'='*60}")
        print(f"  {title}")
        print(f"{'='*60}\n")
    else:
        print(f"{'='*60}\n")


def demo_ai_vs_ai():
    """Demonstrate AI vs AI game."""
    print_separator("AI vs AI Game Demo")

    print("Expert AI (X) vs Beginner AI (O)")
    print()

    state = GameState()
    ai_x = TicTacToeAI("expert")
    ai_o = TicTacToeAI("beginner")

    move_count = 0

    while state.game_status == "ongoing":
        current_ai = ai_x if state.current_player == "X" else ai_o
        current_difficulty = current_ai.difficulty

        print(f"Move {move_count + 1}: {state.current_player} ({current_difficulty})")

        move = current_ai.choose_move(state)
        state = state.make_move(move[0], move[1])

        print(state.to_string_board())
        print()

        move_count += 1

    print(f"Game Over: {state.game_status}")
    if state.winner:
        print(f"Winner: {state.winner}")
    print()


def demo_difficulty_levels():
    """Demonstrate all difficulty levels."""
    print_separator("Difficulty Levels Demo")

    difficulties = ["random", "beginner", "intermediate", "advanced", "expert"]

    print("Testing each difficulty level on same position:")
    print()

    # Create a position where X can win
    state = GameState()
    state = state.make_move(1, 1)  # X
    state = state.make_move(2, 1)  # O
    state = state.make_move(1, 2)  # X
    state = state.make_move(2, 2)  # O

    print("Current position:")
    print(state.to_string_board())
    print("\nX can win at (1, 3). Let's see if different AIs find it:\n")

    for difficulty in difficulties:
        ai = TicTacToeAI(difficulty)
        move = ai.choose_move(state)

        found_winning = "✓ Found it!" if move == (1, 3) else "✗ Missed it"
        print(f"{difficulty:15} → {move}  {found_winning}")

        # Show configuration
        config = ai.get_config_info()
        print(f"                  (iterations: {config['iterations']}, "
              f"epsilon: {config['epsilon']})")
        print()


def demo_dynamic_difficulty():
    """Demonstrate dynamic difficulty adjustment."""
    print_separator("Dynamic Difficulty Adjustment Demo")

    manager = DifficultyManager(initial_difficulty="intermediate")
    stats = PlayerStats()

    print("Starting difficulty: intermediate")
    print()

    # Simulate player winning streak
    print("Simulating player performance...")
    print()

    scenarios = [
        ("Player wins 3 games", ["win", "win", "win"]),
        ("Player wins 5 more games", ["win"] * 5),
        ("Player loses 7 games", ["loss"] * 7),
        ("Player has balanced 5 games", ["win", "loss", "win", "loss", "draw"])
    ]

    for description, results in scenarios:
        print(f"{description}:")

        for result in results:
            stats.add_game_result(result)

        new_difficulty = manager.get_difficulty(stats)

        print(f"  Games played: {stats.games_played}")
        print(f"  Recent win rate: {stats.recent_win_rate:.1%}")
        print(f"  New difficulty: {new_difficulty}")
        print()

    print("Adjustment history:")
    for adjustment in manager.get_adjustment_history():
        print(f"  {adjustment['from']} → {adjustment['to']} "
              f"({adjustment['reason']})")


def demo_self_play():
    """Demonstrate self-play dataset generation."""
    print_separator("Self-Play Dataset Generation Demo")

    print("Generating 10 games between expert AIs...")
    print()

    manager = SelfPlayManager("expert", "expert")

    def progress_callback(current, total):
        """Print progress."""
        if current % 5 == 0 or current == total:
            print(f"  Progress: {current}/{total} games")

    logs = manager.generate_games(10, progress_callback)

    print()
    stats = manager.get_statistics()

    print("Generation complete!")
    print(f"  Total games: {stats['games_played']}")
    print(f"  Total moves logged: {stats['total_moves']}")
    print(f"  X wins: {stats['x_wins']}")
    print(f"  O wins: {stats['o_wins']}")
    print(f"  Draws: {stats['draws']}")
    print(f"  Average moves per game: {stats['avg_moves_per_game']:.1f}")
    print()

    # Show sample log entry
    if logs:
        print("Sample log entry (first move of first game):")
        sample_log = logs[0]
        print(f"  Game ID: {sample_log['game_id']}")
        print(f"  Player: {sample_log['player']}")
        print(f"  Move: {sample_log['chosen_move']}")
        print(f"  Legal moves: {sample_log['legal_moves']}")
        print(f"  MCTS eval: {sample_log['mcts_eval']:.3f}")
        print(f"  Iterations: {sample_log['mcts_iterations']}")


def demo_move_statistics():
    """Demonstrate detailed move statistics."""
    print_separator("Move Statistics Demo")

    state = GameState()
    ai = TicTacToeAI("advanced")

    print("Analyzing position with advanced AI...")
    print()
    print(state.to_string_board())
    print()

    move = ai.choose_move(state)
    stats = ai.get_move_stats()

    print(f"Chosen move: {move}")
    print()

    if stats and stats.get("mcts_used"):
        print("MCTS Statistics:")
        print(f"  Total simulations: {stats['total_simulations']}")
        print(f"  Exploration constant: {stats['exploration_constant']}")
        print(f"  Best move evaluation: {stats['best_eval']:.3f}")
        print()

        print("Visit counts for each legal move:")
        for move_str, visits in stats['visit_counts'].items():
            eval_score = stats['evaluations'][move_str]
            print(f"  {move_str}: {visits} visits (win rate: {eval_score:.1%})")


def demo_logging():
    """Demonstrate move logging."""
    print_separator("Move Logging Demo")

    # Create in-memory logging service
    logging_service = InMemoryLoggingService()

    print("Playing game with move logging enabled...")
    print()

    state = GameState()
    ai_x = TicTacToeAI("intermediate")
    ai_o = TicTacToeAI("intermediate")

    game_id = "demo-game-001"
    move_number = 0

    while state.game_status == "ongoing" and move_number < 9:
        current_ai = ai_x if state.current_player == "X" else ai_o

        # Choose move
        move = current_ai.choose_move(state)

        # Log the move
        move_log = {
            "game_id": game_id,
            "move_number": move_number,
            "player": state.current_player,
            "chosen_move": move,
            "board_state": state.serialize(),
            "legal_moves": state.legal_moves()
        }

        # Add MCTS stats if available
        ai_stats = current_ai.get_move_stats()
        if ai_stats:
            move_log["mcts_eval"] = ai_stats.get("best_eval")

        logging_service.log_move(move_log)

        # Apply move
        state = state.make_move(move[0], move[1])
        move_number += 1

    print(f"Game completed with {move_number} moves")
    print(f"Result: {state.game_status}")
    if state.winner:
        print(f"Winner: {state.winner}")
    print()

    # Retrieve and display logs
    game_logs = logging_service.get_game_logs(game_id)
    print(f"Retrieved {len(game_logs)} move logs from database")
    print()

    print("First 3 moves:")
    for log in game_logs[:3]:
        print(f"  Move {log['move_number']}: {log['player']} → {log['chosen_move']}")


def main():
    """Run all demos."""
    print("\n" + "="*60)
    print("  TicTacToe AI System - Complete Demo")
    print("="*60)

    demo_ai_vs_ai()
    demo_difficulty_levels()
    demo_dynamic_difficulty()
    demo_move_statistics()
    demo_self_play()
    demo_logging()

    print_separator()
    print("Demo complete! All AI features working correctly.")
    print()


if __name__ == "__main__":
    main()
