"""Clear all game data from the database."""
import sys
sys.path.insert(0, 'src')

import psycopg2
from config_local import DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT

print("⚠️  This will DELETE all games and moves from the database!")
response = input("Are you sure you want to continue? (yes/no): ")

if response.lower() != 'yes':
    print("Cancelled.")
    sys.exit(0)

conn = psycopg2.connect(
    dbname=DB_NAME,
    user=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
)
conn.autocommit = True

with conn.cursor() as cur:
    # Get counts before deletion
    cur.execute("SELECT COUNT(*) FROM moves;")
    move_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM games;")
    game_count = cur.fetchone()[0]

    print(f"\nFound {game_count} games and {move_count} moves")

    # Delete all data (cascades to moves)
    print("Deleting...")
    cur.execute("DELETE FROM games;")

    print(f"✅ Deleted all game data")
    print(f"   - {game_count} games removed")
    print(f"   - {move_count} moves removed")

conn.close()
print("\n✅ Database cleared! You can now run the bulk data generator.")
