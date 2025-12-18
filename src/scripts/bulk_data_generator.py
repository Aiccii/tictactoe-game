"""
Bulk Data Generator for TicTacToe AI.

Orchestrates the complete pipeline:
1. Generate self-play games with AI across all difficulty combinations
2. Log all moves to PostgreSQL database with game metadata
3. Export move data to Parquet format for ML training

Usage:
    python bulk_data_generator.py [games_per_combination]

Examples:
    python bulk_data_generator.py 100  # Generate 100 games for each AI difficulty combo
    python bulk_data_generator.py      # Default: 100 games per combination
"""

import sys
import os
from pathlib import Path
from itertools import product

from tictactoe.data import PostgresLoggingService, set_logging_service
from tictactoe.ai.difficulty import DIFFICULTIES
from config_local import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT

# Disable output buffering for real-time progress
os.environ['PYTHONUNBUFFERED'] = '1'


def export_moves_to_parquet(out_path: str = "data/raw/moves_v1.parquet"):
    """Export moves from database to Parquet file."""
    import psycopg2
    import pandas as pd
    import json

    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
    )

    df = pd.read_sql_query("SELECT * FROM v_moves_for_ml;", conn)
    print(f"Rows loaded from DB: {len(df)}")
    print("Columns:", list(df.columns))

    # Convert JSONB columns to strings for Parquet compatibility
    json_columns = ['board_state', 'mcts_visit_counts']
    for col in json_columns:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: json.dumps(x) if x is not None else None)

    df.to_parquet(out_file, index=False)
    print(f"✅ Exported to {out_file.resolve()}")

    conn.close()


def calculate_combination_weight(diff_x: str, diff_o: str) -> float:
    """
    Calculate weight multiplier for a difficulty combination.

    Higher weights for mismatched difficulties (which produce more decisive outcomes).
    Lower weights for matched difficulties (which produce more draws).

    Weighting:
    - Same difficulty (e.g., expert vs expert): 1.0x (mostly draws)
    - One level apart (e.g., advanced vs expert): 2.0x (more wins/losses)
    - Two levels apart (e.g., intermediate vs expert): 3.0x (many wins/losses)
    - Three+ levels apart: 4.0x (guaranteed wins/losses)

    Args:
        diff_x: Difficulty of X player
        diff_o: Difficulty of O player

    Returns:
        Weight multiplier (1.0 to 4.0)
    """
    difficulty_order = ["beginner", "intermediate", "advanced", "expert"]

    try:
        x_index = difficulty_order.index(diff_x)
        o_index = difficulty_order.index(diff_o)
    except ValueError:
        return 1.0

    level_diff = abs(x_index - o_index)

    if level_diff == 0:
        return 1.0
    elif level_diff == 1:
        return 2.0
    elif level_diff == 2:
        return 3.0
    else:  # level_diff >= 3
        return 4.0


def main():
    """Run the complete bulk data generation pipeline."""
    # Parse arguments
    games_per_combination = int(sys.argv[1]) if len(sys.argv) > 1 else 100

    # Get all difficulty levels (excluding 'random' for training data quality)
    difficulty_levels = [d for d in DIFFICULTIES.keys() if d != "random"]

    # Generate all combinations with weights
    all_combinations = list(product(difficulty_levels, repeat=2))
    weighted_combinations = [
        (combo, calculate_combination_weight(combo[0], combo[1]))
        for combo in all_combinations
    ]

    total_combinations = len(all_combinations)
    total_games = sum(games_per_combination * weight for _, weight in weighted_combinations)

    print("\n" + "=" * 70)
    print("BULK DATA GENERATOR FOR TICTACTOE AI")
    print("=" * 70)
    print()
    print(f"Configuration:")
    print(f"  Base games per combination: {games_per_combination}")
    print(f"  Difficulty levels: {', '.join(difficulty_levels)}")
    print(f"  Total combinations: {total_combinations}")
    print(f"  Total games to generate: {int(total_games)} (with weighted multipliers)")
    print(f"  Database: {DB_HOST}:{DB_PORT}/{DB_NAME}")
    print()
    print("Combinations to generate (with weights for decisive outcomes):")
    for i, ((diff_x, diff_o), weight) in enumerate(weighted_combinations, 1):
        actual_games = int(games_per_combination * weight)
        print(f"  {i:2d}. {diff_x:12s} vs {diff_o:12s} → {actual_games:3d} games (weight: {weight}x)")
    print()

    # Step 1: Set up database logging
    print("Step 1: Setting up PostgreSQL logging...")
    try:
        db_service = PostgresLoggingService(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        set_logging_service(db_service)
        print("✅ PostgreSQL logging configured\n")
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        print("Make sure PostgreSQL is running and config_local.py is correct")
        sys.exit(1)

    # Step 2: Generate games for all combinations
    print(f"Step 2: Generating games for all {total_combinations} combinations...")
    print(f"(This may take a while...)\n")

    try:
        import io
        from tictactoe.ai.self_play import SelfPlayManager

        total_moves_generated = 0
        games_completed = 0

        # Create custom progress callback that writes directly to console
        def progress_callback_direct(current, total, combo_index, combo_total):
            percent = (current / total) * 100
            bar_length = 40
            filled = int(bar_length * current / total)
            bar = "█" * filled + "░" * (bar_length - filled)
            sys.stderr.write(f"\r  Combo {combo_index}/{combo_total}: [{bar}] {current}/{total} ({percent:.1f}%)")
            sys.stderr.flush()
            if current == total:
                sys.stderr.write("\n")

        for combo_index, ((difficulty_x, difficulty_o), weight) in enumerate(weighted_combinations, 1):
            actual_games = int(games_per_combination * weight)
            print(f"\n{combo_index}/{total_combinations}: Generating {actual_games} games (weight: {weight}x)")
            print(f"   AI X: {difficulty_x:12s} vs AI O: {difficulty_o:12s}")

            manager = SelfPlayManager(difficulty_x, difficulty_o)

            logs = manager.generate_games(
                actual_games,
                lambda curr, tot: progress_callback_direct(curr, tot, combo_index, total_combinations)
            )

            total_moves_generated += len(logs)
            games_completed += actual_games

            print(f"   ✅ Generated {len(logs)} moves from {actual_games} games")

        print(f"\n✅ All combinations complete!")
        print(f"   Total games: {games_completed}")
        print(f"   Total moves: {total_moves_generated}\n")

    except Exception as e:
        print(f"❌ Failed to generate games: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    # Step 3: Export to Parquet
    print("Step 3: Exporting moves to Parquet...")
    try:
        export_moves_to_parquet("data/raw/moves_all_difficulties.parquet")
        print()
    except Exception as e:
        print(f"❌ Failed to export to Parquet: {e}")
        print("Make sure the v_moves_for_ml view exists in your database")
        sys.exit(1)

    # Summary
    print("=" * 70)
    print("PIPELINE COMPLETE!")
    print("=" * 70)
    print()
    print(f"✅ Generated {games_completed} games across {total_combinations} difficulty combinations")
    print(f"✅ All moves saved to PostgreSQL with game metadata")
    print(f"✅ Data exported to data/raw/moves_all_difficulties.parquet")
    print()
    print("Summary:")
    print(f"  - Total games: {games_completed}")
    print(f"  - Total moves: {total_moves_generated}")
    print(f"  - Games per combination: {games_per_combination}")
    print(f"  - Difficulty combinations: {total_combinations}")
    print()
    print("Next steps:")
    print("  - Use moves_all_difficulties.parquet for ML training")
    print("  - Query database for specific difficulty matchups")
    print("  - Analyze game outcomes by difficulty level")
    print()


if __name__ == "__main__":
    main()
