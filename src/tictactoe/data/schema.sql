------------------------------------------------------------
-- PLAYERS
------------------------------------------------------------
CREATE TABLE IF NOT EXISTS players (
    player_id   SERIAL PRIMARY KEY,
    username    VARCHAR(255) NOT NULL,
    player_type VARCHAR(50)  NOT NULL,  -- human, ai, ml
    skill_level INT,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

------------------------------------------------------------
-- GAMES
------------------------------------------------------------
CREATE TABLE IF NOT EXISTS games (
    game_id          SERIAL PRIMARY KEY,
    game_type        VARCHAR(50) NOT NULL,  -- tictactoe
    start_time       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    end_time         TIMESTAMP,

    player1_id       INT NOT NULL REFERENCES players(player_id),
    player2_id       INT NOT NULL REFERENCES players(player_id),
    player1_type     VARCHAR(50) NOT NULL,
    player2_type     VARCHAR(50) NOT NULL,

    winner_id        INT REFERENCES players(player_id),
    total_moves      INT NOT NULL DEFAULT 0,
    duration_seconds INT,
    game_result      VARCHAR(50)
);

CREATE INDEX IF NOT EXISTS idx_games_players
    ON games (player1_id, player2_id);

------------------------------------------------------------
-- GAME STATES
------------------------------------------------------------
CREATE TABLE IF NOT EXISTS game_states (
    state_id        SERIAL PRIMARY KEY,
    game_id         INT NOT NULL REFERENCES games(game_id) ON DELETE CASCADE,
    move_number     INT NOT NULL,

    state_json      JSONB NOT NULL,
    evaluation_score DOUBLE PRECISION,
    legal_moves     JSONB NOT NULL,

    is_terminal     BOOLEAN NOT NULL DEFAULT FALSE,
    winner_token    VARCHAR(10)
);

CREATE INDEX IF NOT EXISTS idx_states_game
    ON game_states (game_id, move_number);

------------------------------------------------------------
-- MOVES
------------------------------------------------------------
CREATE TABLE IF NOT EXISTS moves (
    move_id             SERIAL PRIMARY KEY,
    game_id             INT NOT NULL REFERENCES games(game_id) ON DELETE CASCADE,

    move_number         INT NOT NULL,
    player_id           INT REFERENCES players(player_id),
    player_token        VARCHAR(1) NOT NULL,

    board_state_before  JSONB NOT NULL,
    board_state_after   JSONB,

    chosen_move_row     INT NOT NULL,
    chosen_move_col     INT NOT NULL,
    legal_moves         JSONB,

    mcts_visit_counts   JSONB,
    mcts_search_depth   INT,
    evaluation_score    DOUBLE PRECISION,
    mcts_iterations     INT,

    difficulty          VARCHAR(20),
    move_time_ms        INT,
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_moves_game
    ON moves (game_id, move_number);

CREATE INDEX IF NOT EXISTS idx_moves_player
    ON moves (player_id);

------------------------------------------------------------
-- VIEW FOR QUICK ML EXTRACTION
------------------------------------------------------------
CREATE OR REPLACE VIEW v_moves_for_ml AS
SELECT
    m.game_id,
    m.move_number,
    m.player_token,
    m.board_state_before AS board_state,
    m.chosen_move_row,
    m.chosen_move_col,
    m.evaluation_score,
    m.mcts_visit_counts,
    m.difficulty,
    g.game_result
FROM moves m
JOIN games g ON g.game_id = m.game_id;
