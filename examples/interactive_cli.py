"""
Interactive command-line TicTacToe game.
Demonstrates full usage of the GameState API with user input.
"""

from tictactoe import GameState


def print_header():
    """Print game header."""
    print("\n" + "=" * 50)
    print("🎮 TicTacToe - Interactive Game")
    print("=" * 50)
    print("Coordinates are 1-based: rows and cols are 1, 2, or 3")
    print("Example: To play top-left, enter: 1 1")
    print("=" * 50 + "\n")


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


def play_game():
    """Main game loop."""
    print_header()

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

    print("\n" + "=" * 50)
    print("🏁 GAME OVER")
    print("=" * 50)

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


def main():
    """Entry point."""
    try:
        play_game()
    except KeyboardInterrupt:
        print("\n\nGame cancelled by user")


if __name__ == "__main__":
    main()