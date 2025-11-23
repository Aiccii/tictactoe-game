"""
Student 3 Integration Demo

This example shows how Student 3's logging service receives data from the AI system.
It demonstrates the complete data flow from AI moves to database storage.
"""

from tictactoe import GameState
from tictactoe.ai import (
    TicTacToeAI,
    InMemoryLoggingService,
    set_logging_service,
    log_move,
    generate_dataset
)
import uuid
import json

from config_local import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT

from tictactoe.ai import set_logging_service
from tictactoe.ai.postgres_logging_service import PostgresLoggingService



def demo_manual_logging():
    """
    Demo 1: Manual logging during a game.

    Shows what data Student 3 receives for each move.
    """

    logged_moves = []

    print("=" * 60)
    print("DEMO 1: Manual Move Logging")
    print("=" * 60)
    print()

    # Set up in-memory logging (Student 3 would use database)
    # logging_service = InMemoryLoggingService()
    # logging_service = PostgresLoggingService()
    # set_logging_service(logging_service)

    # Create a game
    game_id = str(uuid.uuid4())
    state = GameState()
    ai = TicTacToeAI("intermediate")

    print(f"Game ID: {game_id}")
    print(f"AI Difficulty: intermediate")
    print()

    # Play 3 moves
    for i in range(3):
        print(f"--- Move {i + 1} ---")
        print(state.to_string_board())

        # AI chooses move
        move = ai.choose_move(state)
        print(f"AI chose: {move}")

        # Log the move (this is what Student 3 receives)
        move_data = {
            "game_id": game_id,
            "move_number": state.turn_number,
            "player": state.current_player,
            "board_state": state.serialize(),
            "legal_moves": state.legal_moves(),
            "chosen_move": move,
            "mcts_visit_counts": ai.get_visit_counts(),
            "mcts_eval": ai.get_evaluation(),
            "mcts_iterations": ai.get_config_info()['iterations'],
            "difficulty": "intermediate"
        }

        log_move(move_data)
        logged_moves.append(move_data)

        print(f"✅ Move logged to Student 3's service")

        # Make the move
        state = state.make_move(move[0], move[1])
        print()

    # Show what Student 3 received
    print("=" * 60)
    print("DATA STUDENT 3 RECEIVED:")
    print("=" * 60)

    # all_logs = logging_service.get_logs()
    print(f"Total moves logged: {len(logged_moves)}")
    print()

    print("First move data structure:")

    def safe_json(obj):
        if isinstance(obj, dict):
            return {str(k): safe_json(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [safe_json(v) for v in obj]
        return obj

    print(json.dumps(safe_json(logged_moves[0]), indent=2))
    print()


def demo_self_play_logging():
    """
    Demo 2: Self-play dataset generation.

    Shows how Student 3 receives bulk data from self-play games.
    """
    print("=" * 60)
    print("DEMO 2: Self-Play Dataset Generation")
    print("=" * 60)
    print()

    print("Generating 5 expert vs expert games...")
    print()

    # Generate games (Student 3 receives all moves automatically)
    logs = generate_dataset(
        num_games=50,
        difficulty="expert",
        progress_callback=lambda current, total: print(f"  Progress: {current}/{total} games")
    )

    for entry in logs:
        log_move(entry)

    print()
    print(f"✅ Generated {len(logs)} total moves")
    print()

    # Analyze the data Student 3 received
    print("=" * 60)
    print("DATA ANALYSIS:")
    print("=" * 60)

    # Count games
    game_ids = set(log['game_id'] for log in logs)
    print(f"Unique games: {len(game_ids)}")

    # Count by result
    results = {}
    for log in logs:
        result = log.get('game_result', 'unknown')
        results[result] = results.get(result, 0) + 1

    print(f"Moves by result: {results}")

    # Average moves per game
    avg_moves = len(logs) / len(game_ids)
    print(f"Average moves per game: {avg_moves:.1f}")

    print()
    print("Sample move from self-play (shows all fields):")
    sample = logs[0]
    for key in sorted(sample.keys()):
        value = sample[key]
        if isinstance(value, str) and len(value) > 50:
            value = value[:50] + "..."
        print(f"  {key:20s}: {value}")

    print()


def demo_database_service_example():
    """
    Demo 3: Example of how Student 3 would implement their service.

    This shows the code structure (not actual database implementation).
    """
    print("=" * 60)
    print("DEMO 3: Student 3 Database Service Example")
    print("=" * 60)
    print()

    example_code = '''
# Student 3's implementation example:

from tictactoe.ai import LoggingService, set_logging_service
import psycopg2

class Student3DatabaseService(LoggingService):
    """Student 3's actual database logging implementation."""

    def __init__(self, connection_string):
        self.conn = psycopg2.connect(connection_string)

    def log_move(self, move_data: dict) -> None:
        """Save single move to database."""
        cursor = self.conn.cursor()

        cursor.execute("""
            INSERT INTO game_moves (
                game_id, move_number, player, board_state,
                chosen_move, mcts_eval, difficulty, timestamp
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            move_data['game_id'],
            move_data['move_number'],
            move_data['player'],
            move_data['board_state'],
            str(move_data['chosen_move']),
            move_data.get('mcts_eval'),
            move_data.get('difficulty'),
            move_data['timestamp']
        ))

        self.conn.commit()
        print(f"✅ Saved move to database: {move_data['chosen_move']}")

    def log_batch(self, moves_data: list[dict]) -> None:
        """Save multiple moves efficiently."""
        cursor = self.conn.cursor()

        for move_data in moves_data:
            # Use executemany for better performance
            cursor.execute("INSERT INTO game_moves (...) VALUES (...)", (...))

        self.conn.commit()
        print(f"✅ Saved {len(moves_data)} moves to database")


# Student 3 sets up their service:
db_service = Student3DatabaseService("postgresql://localhost/tictactoe")
set_logging_service(db_service)

# Now all AI moves automatically go to Student 3's database!
from tictactoe.ai import generate_dataset
logs = generate_dataset(num_games=1000)  # All logged to database
'''

    print(example_code)


def demo_rest_api_integration():
    """
    Demo 4: How REST API (Student 4/5) triggers logging.

    Shows the complete flow: Frontend → API → AI → Logging
    """
    print("=" * 60)
    print("DEMO 4: REST API Integration Flow")
    print("=" * 60)
    print()

    api_example = '''
# Student 4/5's REST API endpoint:

from flask import Flask, request, jsonify
from tictactoe import GameState
from tictactoe.ai import TicTacToeAI, log_move
import uuid

app = Flask(__name__)

@app.route('/api/ai-move', methods=['POST'])
def get_ai_move():
    """
    Frontend sends board state, returns AI move.
    Logging happens automatically!
    """
    # Get data from frontend (Student 4/5)
    board_state_json = request.json['board_state']
    game_id = request.json.get('game_id', str(uuid.uuid4()))

    # Deserialize state (Student 1)
    state = GameState.deserialize(board_state_json)

    # Get AI move (Student 2)
    ai = TicTacToeAI("intermediate")
    move = ai.choose_move(state)

    # Log the move (Student 3 receives this automatically)
    log_move({
        "game_id": game_id,
        "move_number": state.turn_number,
        "player": state.current_player,
        "board_state": board_state_json,
        "chosen_move": move,
        "mcts_eval": ai.get_evaluation(),
        "difficulty": "intermediate"
    })

    # Return to frontend
    return jsonify({
        "move": move,
        "evaluation": ai.get_evaluation()
    })

# Flow:
# 1. Frontend (Student 5) → POST /api/ai-move
# 2. API (Student 4) → Calls Student 2's AI
# 3. AI (Student 2) → Generates move
# 4. log_move() → Sends to Student 3's database
# 5. API → Returns move to frontend
# 6. Student 3 has complete game history in database
'''

    print(api_example)
    print()
    print("✅ Complete integration: All students' work connected!")
    print()


def main():
    """Run all demos."""
    print("\n")
    print("🎯 STUDENT 3 INTEGRATION DEMONSTRATION")
    print("Shows how AI data flows to Student 3's logging/database")
    print("\n")

    # Run demos
    demo_manual_logging()
    print("\n")

    demo_self_play_logging()
    print("\n")

    demo_database_service_example()
    print("\n")

    demo_rest_api_integration()

    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print()
    print("Student 3 receives move data with these fields:")
    print("  • game_id - Unique identifier")
    print("  • move_number - Sequential number (0-8)")
    print("  • player - 'X' or 'O'")
    print("  • board_state - Complete game state (JSON)")
    print("  • legal_moves - Available moves")
    print("  • chosen_move - Selected move")
    print("  • mcts_visit_counts - Search statistics")
    print("  • mcts_eval - Position evaluation")
    print("  • mcts_iterations - Search depth")
    print("  • difficulty - AI level used")
    print("  • timestamp - UTC timestamp")
    print("  • game_result - Final outcome (self-play)")
    print("  • game_winner - Winner (self-play)")
    print()
    print("Integration steps for Student 3:")
    print("  1. Implement LoggingService protocol")
    print("  2. Create database schema")
    print("  3. Call set_logging_service(your_service)")
    print("  4. All AI moves automatically logged!")
    print()


if __name__ == "__main__":
    db_service = PostgresLoggingService(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    set_logging_service(db_service)

    print("Logging service registered!")

    demo_manual_logging()
    demo_self_play_logging()
