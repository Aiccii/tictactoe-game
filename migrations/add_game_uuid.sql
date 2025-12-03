-- Add game_uuid column to games table
ALTER TABLE games ADD COLUMN IF NOT EXISTS game_uuid VARCHAR(36) UNIQUE;

-- Create index on game_uuid for fast lookups
CREATE INDEX IF NOT EXISTS idx_games_uuid ON games(game_uuid);
