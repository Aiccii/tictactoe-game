"""
Bulk Data Generator for TicTacToe AI.

Orchestrates the complete pipeline:
1. Generate self-play games with AI
2. Log all moves to PostgreSQL database
3. Export move data to Parquet format for ML training

Usage:
    python bulk_data_generator.py [num_games] [difficulty]

Examples:
    python bulk_data_generator.py 1000 expert
    python bulk_data_generator.py 100 intermediate
"""

import sys
import os
from pathlib import Path

from tictactoe.data import PostgresLoggingService, set_logging_service
from tictactoe.ai import generate_dataset
from config_local import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT

# Disable output buffering for real-time progress
os.environ['PYTHONUNBUFFERED'] = '1'


def export_moves_to_parquet(out_path: str = "data/raw/moves_v1.parquet"):
    """Export moves from database to Parquet file."""
    import psycopg2
    import pandas as pd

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
    df.to_parquet(out_file, index=False)
    print(f"✅ Exported to {out_file.resolve()}")

    conn.close()


def main():
    """Run the complete bulk data generation pipeline."""
    # Parse arguments
    num_games = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    difficulty_x = sys.argv[2] if len(sys.argv) > 2 else "expert"
    difficulty_o = sys.argv[3] if len(sys.argv) > 3 else "expert"

    print("\n" + "=" * 70)
    print("BULK DATA GENERATOR FOR TICTACTOE AI")
    print("=" * 70)
    print()
    print(f"Configuration:")
    print(f"  Games to generate: {num_games}")
    print(f"  AI 1 (X) difficulty: {difficulty_x}")
    print(f"  AI 2 (O) difficulty: {difficulty_o}")
    print(f"  Database: {DB_HOST}:{DB_PORT}/{DB_NAME}")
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

    # Step 2: Generate games
    print(f"Step 2: Generating {num_games} self-play games...")
    print(f"(This may take a while...)\n")

    try:
        import io
        from tictactoe.ai.self_play import SelfPlayManager

        manager = SelfPlayManager(difficulty_x, difficulty_o)

        # Suppress [MOVE LOG] console output but keep progress bar
        import subprocess
        devnull = open(os.devnull, 'w')
        old_stdout = sys.stdout
        temp_stdout = io.StringIO()

        # Create custom progress callback that writes directly to console
        def progress_callback_direct(current, total):
            if current % 5 == 0 or current == total:
                percent = (current / total) * 100
                bar_length = 50
                filled = int(bar_length * current / total)
                bar = "█" * filled + "░" * (bar_length - filled)
                sys.stderr.write(f"\r  [{bar}] {current}/{total} ({percent:.1f}%)")
                sys.stderr.flush()
                if current == total:
                    sys.stderr.write("\n")

        logs = manager.generate_games(num_games, progress_callback_direct)

        print(f"\n✅ Generated {len(logs)} total moves\n")
    except Exception as e:
        print(f"❌ Failed to generate games: {e}")
        sys.exit(1)

    # Step 3: Export to Parquet
    print("Step 3: Exporting moves to Parquet...")
    try:
        export_moves_to_parquet("data/raw/moves_v1.parquet")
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
    print("✅ All moves saved to PostgreSQL")
    print("✅ Data exported to data/raw/moves_v1.parquet")
    print()
    print("Next steps:")
    print("  - Use moves_v1.parquet for ML training")
    print("  - Run more generators to expand the dataset")
    print()


if __name__ == "__main__":
    main()
