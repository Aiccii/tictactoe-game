import json
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine

DB_URL = "postgresql+psycopg2://tictactoe_user:tictactoe_password@localhost:5432/tictactoe"

def parse_outcome(metadata):
    if metadata is None:
        return 0

    if isinstance(metadata, str):
        metadata = json.loads(metadata)

    final_board_state = metadata.get("final_board_state")
    if final_board_state is None:
        return 0

    if isinstance(final_board_state, str):
        final_board_state = json.loads(final_board_state)

    winner = final_board_state.get("winner")
    if winner == "X":
        return 1
    if winner == "O":
        return -1
    return 0  # draw/unknown

def main():
    engine = create_engine(DB_URL)

    # 1) pull all moves
    moves = pd.read_sql("SELECT * FROM moves", engine)

    # 2) pull games with outcome data from metadata
    games = pd.read_sql("SELECT game_id, metadata FROM games", engine)
    games["outcome"] = games["metadata"].apply(parse_outcome)
    outcomes = games[["game_id", "outcome"]]

    # 3) join outcome back to every move row
    labeled = moves.merge(outcomes, on="game_id", how="left")

    # 4) save parquet for NN training
    output_path = Path("data/processed")
    output_path.mkdir(parents=True, exist_ok=True)
    labeled.to_parquet(output_path / "moves_with_outcomes.parquet", index=False)

    print("Saved:", "data/processed/moves_with_outcomes.parquet")
    print(outcomes["outcome"].value_counts(dropna=False))

if __name__ == "__main__":
    main()
