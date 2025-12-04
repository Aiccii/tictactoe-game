#!/usr/bin/env python3
"""
Quick test script for TicTacToe API.

Run this after starting the API with: ./start_api.sh
"""
import requests
import json
import time

API_BASE = "http://localhost:8000"


def print_board(board):
    """Print the board in a nice format."""
    symbols = {None: " ", "X": "X", "O": "O"}
    print("\n  Current Board:")
    print("  -------------")
    for i, row in enumerate(board):
        print(f"  {symbols[row[0]]} | {symbols[row[1]]} | {symbols[row[2]]}")
        if i < 2:
            print("  -----------")
    print("  -------------\n")


def test_api():
    """Test the API with a complete game flow."""
    print("=" * 60)
    print("🎮 TicTacToe API Test")
    print("=" * 60)

    # 1. Health check
    print("\n1️⃣  Checking API health...")
    response = requests.get(f"{API_BASE}/health")
    health = response.json()
    print(f"   Status: {health['status']}")
    print(f"   Database: {health['database']}")
    print(f"   Version: {health['version']}")

    if health['status'] != 'healthy':
        print("\n❌ API is not healthy. Please check the logs.")
        return

    # 2. Create a game
    print("\n2️⃣  Creating a new game (Player vs AI - Intermediate)...")
    response = requests.post(
        f"{API_BASE}/api/v1/games",
        json={
            "mode": "pvai",
            "player_symbol": "X",
            "ai_difficulty": "intermediate"
        }
    )
    game = response.json()
    game_id = game['game_id']
    print(f"   Game ID: {game_id}")
    print(f"   Mode: {game['mode']}")
    print(f"   You are: {game['player_symbol']}")
    print(f"   AI is: {game['ai_symbol']} ({game['ai_difficulty']})")
    print_board(game['board'])

    # 3. Make moves
    moves = [
        (2, 2),  # Center
        (1, 1),  # Top-left
        (3, 3),  # Bottom-right
    ]

    for i, (row, col) in enumerate(moves, 1):
        if game.get('game_over'):
            break

        print(f"\n3️⃣ .{i} Making move at ({row}, {col})...")
        response = requests.post(
            f"{API_BASE}/api/v1/games/{game_id}/moves",
            json={"row": row, "col": col}
        )

        if response.status_code != 200:
            error = response.json()
            print(f"   ❌ Error: {error}")
            if 'legal_moves' in error:
                print(f"   Legal moves: {error['legal_moves']}")
            continue

        move_result = response.json()

        print(f"   ✅ Your move: ({row}, {col})")
        if move_result.get('ai_move'):
            ai_move = move_result['ai_move']
            print(f"   🤖 AI responded: ({ai_move['row']}, {ai_move['col']}) "
                  f"[thought for {ai_move['think_time_ms']}ms]")

        print_board(move_result['board'])
        print(f"   Status: {move_result['status']}")

        if move_result['game_over']:
            print(f"\n   🎉 Game Over!")
            if move_result['winner']:
                winner = "You" if move_result['winner'] == game['player_symbol'] else "AI"
                print(f"   Winner: {winner} ({move_result['winner']})")
            else:
                print(f"   Result: Draw")
            break

        game = move_result  # Update for next iteration

    # 4. Get final game state
    print(f"\n4️⃣  Fetching final game state...")
    response = requests.get(f"{API_BASE}/api/v1/games/{game_id}")
    final_game = response.json()
    print(f"   Status: {final_game['status']}")
    print(f"   Game Over: {final_game['game_over']}")

    # 5. List all games
    print(f"\n5️⃣  Listing all games...")
    response = requests.get(f"{API_BASE}/api/v1/games")
    games_list = response.json()
    print(f"   Total games: {games_list['total']}")
    for g in games_list['games'][:3]:  # Show first 3
        print(f"   - {g['game_id'][:8]}... | {g['mode']} | {g['status']}")

    # 6. Delete the game
    print(f"\n6️⃣  Cleaning up - deleting game...")
    response = requests.delete(f"{API_BASE}/api/v1/games/{game_id}")
    if response.status_code == 204:
        print(f"   ✅ Game deleted successfully")
    else:
        print(f"   ❌ Failed to delete game")

    print("\n" + "=" * 60)
    print("✅ Test completed successfully!")
    print("=" * 60)
    print("\n💡 Try the interactive docs at: http://localhost:8000/docs\n")


if __name__ == "__main__":
    try:
        test_api()
    except requests.exceptions.ConnectionError:
        print("\n❌ Could not connect to API at http://localhost:8000")
        print("   Make sure the API is running with: ./start_api.sh\n")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}\n")
