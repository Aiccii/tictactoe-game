""""
Interactive command-line TicTacToe game.
Demonstrates full usage of the GameState API with user input.
Supports 2-player mode and AI opponent with multiple difficulty levels.
"""

from tictactoe import GameState
from tictactoe.ai import TicTacToeAI, DifficultyManager, PlayerStats, DIFFICULTIES
from tictactoe.ai import MLPlayer, MLServiceError


def print_header():
    """Print game header."""
    print("\n" + "=" * 60)
    print("🎮 TicTacToe - Interactive Game")
    print("=" * 60)
    print("Coordinates are 1-based: rows and cols are 1, 2, or 3")
    print("Example: To play top-left, enter: 1 1")
    print("=" * 60 + "\n")


def select_game_mode() -> str:
    """
    Let user select game mode.

    Returns:
        'pvp' for 2-player, 'ai' for vs AI, or 'ml' for vs ML AI
    """
    print("\n" + "=" * 60)
    print("SELECT GAME MODE")
    print("=" * 60)
    print("1. Two Players (Local)")
    print("2. Player vs AI (MCTS)")
    print("3. Player vs ML AI (Neural Network)")
    print("=" * 60)

    while True:
        try:
            choice = input("\nEnter your choice (1, 2, or 3): ").strip()

            if choice == "1":
                return "pvp"
            elif choice == "2":
                return "ai"
            elif choice == "3":
                return "ml"
            else:
                print("❌ Please enter 1, 2, or 3")
        except KeyboardInterrupt:
            print("\n\nGame cancelled by user")
            exit(0)


def select_ai_mode() -> tuple[str, str | None]:
    """
    Let user select AI difficulty mode.

    Returns:
        Tuple of (mode, difficulty) where mode is 'adaptive' or 'fixed'
        and difficulty is the level name or None for adaptive
    """
    print("\n" + "=" * 60)
    print("SELECT AI MODE")
    print("=" * 60)
    print("1. Adaptive Difficulty (AI adjusts to your skill)")
    print("2. Fixed Difficulty (Choose specific level)")
    print("=" * 60)

    while True:
        try:
            choice = input("\nEnter your choice (1 or 2): ").strip()

            if choice == "1":
                return ("adaptive", None)
            elif choice == "2":
                difficulty = select_difficulty()
                return ("fixed", difficulty)
            else:
                print("❌ Please enter 1 or 2")
        except KeyboardInterrupt:
            print("\n\nGame cancelled by user")
            exit(0)


def select_difficulty() -> str:
    """
    Let user select specific AI difficulty level.

    Returns:
        Difficulty level name
    """
    print("\n" + "=" * 60)
    print("SELECT AI DIFFICULTY LEVEL")
    print("=" * 60)

    levels = list(DIFFICULTIES.keys())
    for i, level in enumerate(levels, 1):
        config = DIFFICULTIES[level]
        print(f"{i}. {level.upper():15} - Iterations: {config.iterations:5}, "
              f"Randomness: {config.epsilon:.0%}")

    print("=" * 60)

    while True:
        try:
            choice = input(f"\nEnter your choice (1-{len(levels)}): ").strip()
            choice_num = int(choice)

            if 1 <= choice_num <= len(levels):
                selected = levels[choice_num - 1]
                print(f"\n✅ Selected: {selected.upper()}")
                return selected
            else:
                print(f"❌ Please enter a number between 1 and {len(levels)}")
        except ValueError:
            print("❌ Please enter a valid number")
        except KeyboardInterrupt:
            print("\n\nGame cancelled by user")
            exit(0)


def print_board(game: GameState):
    """Print the current board state."""
    print("\nCurrent Board:")
    print(game.to_string_board())
    print()


def get_move() -> tuple[int, int]:
    """
    Get move from user input.

    Returns:
        (row, col) tuple with 1-based coordinates
    """
    while True:
        try:
            user_input = input("Enter your move (row col): ").strip()
            parts = user_input.split()

            if len(parts) != 2:
                print("❌ Please enter exactly two numbers separated by space")
                continue

            row = int(parts[0])
            col = int(parts[1])

            if not (1 <= row <= 3 and 1 <= col <= 3):
                print("❌ Numbers must be between 1 and 3")
                continue

            return row, col

        except ValueError:
            print("❌ Please enter valid numbers")
        except KeyboardInterrupt:
            print("\n\nGame cancelled by user")
            exit(0)


def play_pvp():
    """Two-player game mode."""
    print_header()
    print("🎮 TWO PLAYER MODE")
    print("Player 1: X | Player 2: O\n")

    game = GameState()

    while game.game_status == "ongoing":
        print_board(game)
        print(f"Current player: {game.current_player}")

        # Show legal moves
        legal = game.legal_moves()
        print(f"Legal moves ({len(legal)} available): {legal}")

        # Get move from user
        while True:
            row, col = get_move()

            try:
                game = game.make_move(row, col)
                break
            except ValueError as e:
                print(f"❌ Invalid move: {e}")
                print("Please try again.")

    # Game over
    print_board(game)

    print("\n" + "=" * 60)
    print("🏁 GAME OVER")
    print("=" * 60)

    if game.game_status == "win":
        print(f"🎉 {game.winner} wins!")
    else:
        print("🤝 It's a draw!")

    print(f"\nTotal moves: {game.turn_number}")
    print("\nMove History:")
    for i, (row, col, player) in enumerate(game.move_history, 1):
        print(f"  {i}. {player} → ({row}, {col})")

    # Ask to save game
    save = input("\nSave game to JSON? (y/n): ").strip().lower()
    if save == 'y':
        json_str = game.serialize()
        filename = "tictactoe_game.json"
        with open(filename, 'w') as f:
            f.write(json_str)
        print(f"✅ Game saved to {filename}")


def play_vs_ai(ai_mode: str, difficulty: str | None):
    """
    Player vs AI game mode.

    Args:
        ai_mode: 'adaptive' or 'fixed'
        difficulty: Difficulty level (for fixed mode) or None (for adaptive)
    """
    print_header()

    # Setup AI
    if ai_mode == "adaptive":
        print("🤖 ADAPTIVE AI MODE")
        print("AI will adjust to your skill level\n")
        difficulty_manager = DifficultyManager(initial_difficulty="intermediate")
        player_stats = PlayerStats()
        current_difficulty = "intermediate"
    else:
        print(f"🤖 AI OPPONENT: {difficulty.upper()}")
        config = DIFFICULTIES[difficulty]
        print(f"Iterations: {config.iterations}, Randomness: {config.epsilon:.0%}\n")
        current_difficulty = difficulty
        difficulty_manager = None
        player_stats = None

    print("You are X, AI is O\n")

    game = GameState()
    ai = TicTacToeAI(current_difficulty)

    while game.game_status == "ongoing":
        print_board(game)

        if game.current_player == "X":
            # Human player's turn
            print(f"Your turn (X)")
            legal = game.legal_moves()
            print(f"Legal moves ({len(legal)} available): {legal}")

            while True:
                row, col = get_move()

                try:
                    game = game.make_move(row, col)
                    break
                except ValueError as e:
                    print(f"❌ Invalid move: {e}")
                    print("Please try again.")

        else:
            # AI player's turn
            print(f"AI's turn (O) - Difficulty: {current_difficulty.upper()}")
            print("AI is thinking...")

            move = ai.choose_move(game)
            print(f"AI plays: {move}")

            game = game.make_move(move[0], move[1])

    # Game over
    print_board(game)

    print("\n" + "=" * 60)
    print("🏁 GAME OVER")
    print("=" * 60)

    if game.game_status == "win":
        if game.winner == "X":
            print(f"🎉 You win!")
            result = "win"
        else:
            print(f"🤖 AI wins!")
            result = "loss"
    else:
        print("🤝 It's a draw!")
        result = "draw"

    # Update stats for adaptive mode
    if ai_mode == "adaptive" and player_stats is not None:
        player_stats.add_game_result(result)
        print(f"\nYour stats: {player_stats.wins}W - {player_stats.losses}L - {player_stats.draws}D")
        print(f"Win rate: {player_stats.win_rate:.1%}")

        if difficulty_manager is not None:
            new_difficulty = difficulty_manager.get_difficulty(player_stats)
            if new_difficulty != current_difficulty:
                print(f"\n📊 Difficulty adjusted: {current_difficulty.upper()} → {new_difficulty.upper()}")

    print(f"\nTotal moves: {game.turn_number}")
    print("\nMove History:")
    for i, (row, col, player) in enumerate(game.move_history, 1):
        marker = "You" if player == "X" else "AI"
        print(f"  {i}. {marker:3} ({player}) → ({row}, {col})")

    # Ask to save game
    save = input("\nSave game to JSON? (y/n): ").strip().lower()
    if save == 'y':
        json_str = game.serialize()
        filename = "tictactoe_game.json"
        with open(filename, 'w') as f:
            f.write(json_str)
        print(f"✅ Game saved to {filename}")


def play_vs_ml(base_url: str = "http://localhost:8000"):
    """
    Player vs ML AI game mode.

    Args:
        base_url: Base URL of the ML service
    """
    print_header()
    print("🧠 ML AI OPPONENT (Neural Network)")
    print(f"Connecting to ML service at {base_url}...\n")

    # Create ML player and check connection
    ml_player = MLPlayer(base_url=base_url)

    if not ml_player.health_check():
        print("❌ Could not connect to ML service!")
        print(f"   Make sure the ML API is running at {base_url}")
        print("   Start it with: uvicorn api:app --port 8000")
        return

    print("✅ Connected to ML service!")
    print("You are X, ML AI is O\n")

    game = GameState()

    while game.game_status == "ongoing":
        print_board(game)

        if game.current_player == "X":
            # Human player's turn
            print("Your turn (X)")
            legal = game.legal_moves()
            print(f"Legal moves ({len(legal)} available): {legal}")

            while True:
                row, col = get_move()

                try:
                    game = game.make_move(row, col)
                    break
                except ValueError as e:
                    print(f"❌ Invalid move: {e}")
                    print("Please try again.")

        else:
            # ML AI player's turn
            print("ML AI's turn (O)")
            print("ML AI is thinking...")

            try:
                move = ml_player.choose_move(game)
                print(f"ML AI plays: {move}")
                game = game.make_move(move[0], move[1])
            except MLServiceError as e:
                print(f"❌ ML service error: {e}")
                print("Falling back to random move...")
                import random
                legal = game.legal_moves()
                move = random.choice(legal)
                print(f"Random move: {move}")
                game = game.make_move(move[0], move[1])

    # Game over
    print_board(game)

    print("\n" + "=" * 60)
    print("🏁 GAME OVER")
    print("=" * 60)

    if game.game_status == "win":
        if game.winner == "X":
            print("🎉 You win!")
        else:
            print("🧠 ML AI wins!")
    else:
        print("🤝 It's a draw!")

    print(f"\nTotal moves: {game.turn_number}")
    print("\nMove History:")
    for i, (row, col, player) in enumerate(game.move_history, 1):
        marker = "You" if player == "X" else "ML AI"
        print(f"  {i}. {marker:5} ({player}) → ({row}, {col})")

    # Ask to save game
    save = input("\nSave game to JSON? (y/n): ").strip().lower()
    if save == 'y':
        json_str = game.serialize()
        filename = "tictactoe_ml_game.json"
        with open(filename, 'w') as f:
            f.write(json_str)
        print(f"✅ Game saved to {filename}")


def play_game():
    """Main game controller."""
    # Select game mode
    mode = select_game_mode()

    if mode == "pvp":
        play_pvp()
    elif mode == "ml":
        play_vs_ml()
    else:
        # AI mode - select adaptive or fixed
        ai_mode, difficulty = select_ai_mode()
        play_vs_ai(ai_mode, difficulty)


def main():
    """Entry point."""
    try:
        play_game()
    except KeyboardInterrupt:
        print("\n\nGame cancelled by user")


if __name__ == "__main__":
    main()