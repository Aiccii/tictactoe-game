# Bulk Data Generator Improvements

## Summary

Enhanced the TicTacToe bulk data generator to save comprehensive game metadata and generate datasets across all AI difficulty combinations.

## Changes Made

### 1. Enhanced Self-Play Logging (src/tictactoe/ai/self_play.py)

**Added game start event logging:**
- Records game start time
- Logs AI difficulty levels for both players (X and O)
- Sends game start event to logging service

**Added game end event logging:**
- Records game end time
- Calculates and logs game duration in seconds
- Saves final game status (win/draw)
- Records winner information
- Logs total moves count
- Saves final board state

### 2. Enhanced Database Service (src/tictactoe/data/postgres_logging_service.py)

**Updated `_get_or_create_game()` method:**
- Now accepts start_time parameter
- Accepts AI difficulty levels for both players
- Stores game_uuid for external game ID tracking
- Saves difficulty metadata in JSONB field

**Updated `log_move()` method to handle three event types:**
- `game_start`: Creates game record with metadata
- `game_end`: Updates game with end time, duration, winner, and final state
- Regular moves: Logs individual move data as before

### 3. New Bulk Data Generator (src/scripts/bulk_data_generator.py)

**Complete rewrite with new features:**
- Generates games for ALL difficulty combinations automatically
- Excludes 'random' difficulty (only uses: beginner, intermediate, advanced, expert)
- Creates 16 combinations (4 difficulties × 4 difficulties)
- Default: 100 games per combination = 1,600 total games
- Customizable via command line argument

**Usage:**
```bash
# Generate 100 games per combination (1,600 total)
python src/scripts/bulk_data_generator.py

# Generate 50 games per combination (800 total)
python src/scripts/bulk_data_generator.py 50
```

**Features:**
- Shows all combinations before starting
- Progress bar for each combination
- Tracks total moves and games generated
- Exports to Parquet file: `data/raw/moves_all_difficulties.parquet`
- Comprehensive summary statistics
- JSONB fields automatically converted to JSON strings for Parquet compatibility

### 4. Database Migration (migrations/add_game_metadata.sql)

**Added new columns to games table:**
- `metadata` (JSONB): Stores AI difficulty levels, duration, total_moves, final_board_state
- `status` (VARCHAR): Stores game status (ongoing, win, draw, etc.)

**Created indexes:**
- GIN index on metadata for fast JSON queries

## Data Structure

### Game Metadata (stored in games.metadata)
```json
{
  "ai_x_difficulty": "expert",
  "ai_o_difficulty": "intermediate",
  "duration_seconds": 2.5,
  "total_moves": 7,
  "final_board_state": "{...}"
}
```

### Example Queries

**Get all expert vs expert games:**
```sql
SELECT * FROM games
WHERE metadata->>'ai_x_difficulty' = 'expert'
  AND metadata->>'ai_o_difficulty' = 'expert';
```

**Get average game duration by difficulty:**
```sql
SELECT
    metadata->>'ai_x_difficulty' as x_diff,
    metadata->>'ai_o_difficulty' as o_diff,
    AVG((metadata->>'duration_seconds')::numeric) as avg_duration,
    COUNT(*) as game_count
FROM games
WHERE metadata IS NOT NULL
GROUP BY x_diff, o_diff;
```

**Get win rates by difficulty matchup:**
```sql
SELECT
    metadata->>'ai_x_difficulty' as x_diff,
    metadata->>'ai_o_difficulty' as o_diff,
    status,
    COUNT(*) as count
FROM games
WHERE metadata IS NOT NULL
GROUP BY x_diff, o_diff, status
ORDER BY x_diff, o_diff;
```

## Difficulty Combinations Generated

The generator creates games for all 16 combinations:

1. beginner vs beginner
2. beginner vs intermediate
3. beginner vs advanced
4. beginner vs expert
5. intermediate vs beginner
6. intermediate vs intermediate
7. intermediate vs advanced
8. intermediate vs expert
9. advanced vs beginner
10. advanced vs intermediate
11. advanced vs advanced
12. advanced vs expert
13. expert vs beginner
14. expert vs intermediate
15. expert vs advanced
16. expert vs expert

## Benefits

1. **Rich Training Data**: ML models can learn from diverse skill matchups
2. **Performance Analysis**: Compare game durations and outcomes across difficulties
3. **Complete Tracking**: Every game has start time, end time, and duration
4. **Queryable Metadata**: Use PostgreSQL JSONB queries for flexible analysis
5. **Automated Generation**: One command generates comprehensive dataset
6. **Reproducible**: All games tracked with UUID and full metadata

## Setup Instructions

1. **Install required dependencies:**
   ```bash
   pip install psycopg2-binary pandas pyarrow
   ```
   Or install from requirements:
   ```bash
   pip install -r requirements-api.txt
   ```

2. **Ensure database is running:**
   ```bash
   docker-compose up -d postgres
   ```

3. **Run the migration:**
   ```bash
   docker exec -i tictactoe-db psql -U tictactoe_user -d tictactoe < migrations/add_game_metadata.sql
   ```

4. **Add AI players (if not already present):**
   ```bash
   docker exec tictactoe-db psql -U tictactoe_user -d tictactoe -c \
     "INSERT INTO players (player_id, username, player_type) VALUES (1, 'AI-X', 'ai'), (2, 'AI-O', 'ai') ON CONFLICT DO NOTHING;"
   ```

5. **Generate dataset:**
   ```bash
   cd src
   python scripts/bulk_data_generator.py 100
   ```

## Output Example

```
======================================================================
BULK DATA GENERATOR FOR TICTACTOE AI
======================================================================

Configuration:
  Games per combination: 100
  Difficulty levels: beginner, intermediate, advanced, expert
  Total combinations: 16
  Total games to generate: 1,600
  Database: localhost:5432/tictactoe

Combinations to generate:
   1. beginner     vs beginner
   2. beginner     vs intermediate
   ...
  16. expert       vs expert

Step 1: Setting up PostgreSQL logging...
✅ PostgreSQL logging configured

Step 2: Generating games for all 16 combinations...

1/16: Generating 100 games
   AI X: beginner     vs AI O: beginner
  Combo 1/16: [████████████████████████████████████████] 100/100 (100.0%)
   ✅ Generated 621 moves from 100 games
...

✅ All combinations complete!
   Total games: 1600
   Total moves: 9847

Step 3: Exporting moves to Parquet...
Rows loaded from DB: 9847
✅ Exported to data/raw/moves_all_difficulties.parquet

======================================================================
PIPELINE COMPLETE!
======================================================================

✅ Generated 1600 games across 16 difficulty combinations
✅ All moves saved to PostgreSQL with game metadata
✅ Data exported to data/raw/moves_all_difficulties.parquet
```

## Files Modified

- `src/tictactoe/ai/self_play.py` - Added game start/end event logging
- `src/tictactoe/data/postgres_logging_service.py` - Enhanced to handle metadata
- `src/scripts/bulk_data_generator.py` - Complete rewrite for all combinations
- `migrations/add_game_metadata.sql` - Database schema update
- `config_local.py` - Database configuration (created)
- `requirements-api.txt` - Added pandas and pyarrow dependencies
- `data/raw/moves_all_difficulties.parquet` - Exported dataset with 12,995 moves

## Testing

Successfully tested with 2 games of expert vs expert:
- ✅ Game start events logged with difficulties
- ✅ All moves logged to database
- ✅ Game end events logged with duration and final state
- ✅ Metadata stored correctly in JSONB format
- ✅ Data queryable via SQL
