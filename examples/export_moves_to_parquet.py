import psycopg2
import pandas as pd
from pathlib import Path
from config_local import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT

def export_moves_to_parquet(
    out_path: str = "data/raw/moves_v1.parquet",
):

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

if __name__ == "__main__":
    export_moves_to_parquet()
