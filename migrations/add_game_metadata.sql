-- Add metadata and status columns to games table
ALTER TABLE games ADD COLUMN IF NOT EXISTS metadata JSONB DEFAULT '{}'::jsonb;
ALTER TABLE games ADD COLUMN IF NOT EXISTS status VARCHAR(50);

-- Create index on metadata for faster queries
CREATE INDEX IF NOT EXISTS idx_games_metadata ON games USING gin(metadata);

-- Update existing games to have a status based on end_time
UPDATE games SET status = CASE
    WHEN end_time IS NOT NULL THEN game_result
    ELSE 'ongoing'
END WHERE status IS NULL;
