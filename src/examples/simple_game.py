"""
Simple example of using the TicTacToe engine.
Demonstrates a pre-programmed game sequence.
"""

from tictactoe import GameState


def main():
    """Run a simple pre-programmed game."""
    print("=" * 50)
    print("TicTacToe Engine - Simple Game Example")
    print("=" * 50)
    print()

    # Create a new game
    game = GameState()

    # Pre-programmed moves (1-based indexing)
    moves = [
        (1, 1, "X plays top-left"),
        (2, 2, "O plays center"),
        (1, 2, "X plays top-middle"),
        (2, 1, "O plays middle-left"),
        (1, 3, "X plays top-right - X WINS!"),
    ]

    print("Initial board:")
    print(game.to_string_board())
    print()

    # Play the game
    for row, col, description in moves:
        print(f"Move: {description} at ({row}, {col})")
        game = game.make_move(row, col)
        print(game.to_string_board())
        print(f"Status: {game.game_status}")

        if game.game_status != "ongoing":
            if game.winner:
                print(f"\n🎉 {game.winner} wins!")
            else:
                print("\n🤝 It's a draw!")
            break

        print(f"Next player: {game.current_player}")
        print()

    # Show move history
    print("\n" + "=" * 50)
    print("Move History (1-based coordinates):")
    for i, (row, col, player) in enumerate(game.move_history, 1):
        print(f"  {i}. {player} → ({row}, {col})")

    # Demonstrate serialization
    print("\n" + "=" * 50)
    print("Serialization Demo:")
    json_str = game.serialize()
    print(f"JSON: {json_str}")

    restored = GameState.deserialize(json_str)
    print(f"Restored successfully: {restored == game}")


if __name__ == "__main__":
    main()