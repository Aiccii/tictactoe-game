from typing import Dict, Any, List
from datetime import datetime
import psycopg2
from psycopg2.extras import Json

from .logging_adapter import LoggingService

class PostgresLoggingService(LoggingService):
    """
    - Receives move_data dicts from the logging adapter
    - Ensures a row exists in `games`
    - Inserts each move into `moves`
    """

    def __init__(
            self,
            dbname: str,
            user: str,
            password: str,
            host: str = "localhost",
            port: int = 5432,
    ):
        self.conn = psycopg2.connect(
            dbname=dbname,
            user=user,
            password=password,
            host=host,
            port=port,
        )
        self.conn.autocommit = True

        self.game_id_map: dict[str, int] = {}
        self.ai_x_id = 1
        self.ai_o_id = 2

    def _get_or_create_game(self, external_game_id: str, start_time: datetime = None,
                             ai_x_difficulty: str = None, ai_o_difficulty: str = None) -> int:
        """
        Map external string game_id (from AI/self_play) to integer games.game_id.
        Creates a game row on first use.
        """
        if external_game_id in self.game_id_map:
            return self.game_id_map[external_game_id]

        with self.conn.cursor() as cur:
            # Create game with metadata
            cur.execute(
                """
                INSERT INTO games (
                    game_type,
                    game_uuid,
                    player1_id, player2_id,
                    player1_type, player2_type,
                    start_time,
                    metadata
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING game_id;
                """,
                (
                    "tictactoe",
                    external_game_id,
                    self.ai_x_id, self.ai_o_id,
                    "ai", "ai",
                    start_time or datetime.utcnow(),
                    Json({
                        "ai_x_difficulty": ai_x_difficulty,
                        "ai_o_difficulty": ai_o_difficulty
                    })
                )
            )
            (db_game_id,) = cur.fetchone()

        self.game_id_map[external_game_id] = db_game_id
        return db_game_id

    # ---------- LoggingService implementation ----------

    def log_move(self, move_data: Dict[str, Any]) -> None:
        """
        Save a single move into the database.

        move_data format (from logging_adapter / self_play):
          - game_id: str (UUID)
          - event_type: "game_start", "game_end", or None (regular move)
          - move_number: int
          - player: "X" or "O"
          - board_state: JSON-serializable dict (GameState.serialize())
          - legal_moves: list of moves
          - chosen_move: (row, col)
          - mcts_visit_counts: dict
          - mcts_search_depth: int
          - mcts_eval: float
          - mcts_iterations: int
          - difficulty: str
          - timestamp: ISO string
          - game_result, game_winner (from self_play)
        """
        ext_game_id: str = move_data["game_id"]
        event_type = move_data.get("event_type")

        # Handle game start event
        if event_type == "game_start":
            ts_str = move_data.get("start_time") or move_data.get("timestamp")
            start_time = datetime.fromisoformat(ts_str) if ts_str else datetime.utcnow()
            ai_x_difficulty = move_data.get("ai_x_difficulty")
            ai_o_difficulty = move_data.get("ai_o_difficulty")
            self._get_or_create_game(ext_game_id, start_time, ai_x_difficulty, ai_o_difficulty)
            return

        # Handle game end event
        if event_type == "game_end":
            db_game_id = self.game_id_map.get(ext_game_id)
            if db_game_id is None:
                return

            ts_str = move_data.get("end_time") or move_data.get("timestamp")
            end_time = datetime.fromisoformat(ts_str) if ts_str else datetime.utcnow()
            game_status = move_data.get("game_status")
            winner = move_data.get("winner")
            duration_seconds = move_data.get("duration_seconds")
            final_board_state = move_data.get("final_board_state")

            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE games
                    SET end_time = %s,
                        status = %s,
                        winner_id = CASE
                            WHEN %s = 'X' THEN player1_id
                            WHEN %s = 'O' THEN player2_id
                            ELSE NULL
                        END,
                        metadata = COALESCE(metadata, '{}'::jsonb) || %s
                    WHERE game_id = %s;
                    """,
                    (
                        end_time,
                        game_status,
                        winner, winner,
                        Json({
                            "duration_seconds": duration_seconds,
                            "total_moves": move_data.get("total_moves"),
                            "final_board_state": final_board_state
                        }),
                        db_game_id
                    )
                )
            return

        # Handle regular move
        db_game_id = self._get_or_create_game(ext_game_id)

        move_number: int = move_data["move_number"]
        player_token: str = move_data["player"]

        # Determine player_id based on token (X = player1, O = player2)
        player_id = self.ai_x_id if player_token == "X" else self.ai_o_id

        board_state = move_data["board_state"]
        legal_moves = move_data.get("legal_moves")
        chosen_row, chosen_col = move_data["chosen_move"]
        mcts_visit_counts = move_data.get("mcts_visit_counts")
        if isinstance(mcts_visit_counts, dict):
            mcts_visit_counts = {str(k): v for k, v in mcts_visit_counts.items()}
        mcts_search_depth = move_data.get("mcts_search_depth")
        mcts_eval = move_data.get("mcts_eval")
        mcts_iterations = move_data.get("mcts_iterations")
        difficulty = move_data.get("difficulty")
        move_time_ms = move_data.get("move_time_ms")
        ts_str = move_data.get("timestamp")
        created_at = datetime.fromisoformat(ts_str) if ts_str else datetime.utcnow()

        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO moves (
                    game_id,
                    move_number,
                    player_id,
                    player_token,
                    board_state_before,
                    chosen_move_row,
                    chosen_move_col,
                    legal_moves,
                    mcts_visit_counts,
                    mcts_search_depth,
                    evaluation_score,
                    mcts_iterations,
                    difficulty,
                    move_time_ms,
                    created_at
                )
                VALUES (
                    %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s,
                    %s, %s,
                    %s, %s, %s
                );
                """,
                (
                    db_game_id,
                    move_number,
                    player_id,
                    player_token,
                    Json(board_state),
                    chosen_row,
                    chosen_col,
                    Json(legal_moves) if legal_moves is not None else None,
                    Json(mcts_visit_counts) if mcts_visit_counts is not None else None,
                    mcts_search_depth,
                    mcts_eval,
                    mcts_iterations,
                    difficulty,
                    move_time_ms,
                    created_at
                )
            )

    def log_batch(self, moves_data: List[Dict[str, Any]]) -> None:
        """
        Naive batch: just call log_move in a loop.
        (to be optmized later)
        """
        for move in moves_data:
            self.log_move(move)
