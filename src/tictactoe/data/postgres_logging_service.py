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

    def _get_or_create_game(self, external_game_id: str) -> int:
        """
        Map external string game_id (from AI/self_play) to integer games.game_id.
        Creates a game row on first use.
        """
        if external_game_id in self.game_id_map:
            return self.game_id_map[external_game_id]

        with self.conn.cursor() as cur:
            # For Sprint 1, keeping things simple:
            # - game_type = 'tictactoe'
            # - player1/2 = AI players
            cur.execute(
                """
                INSERT INTO games (
                    game_type,
                    player1_id, player2_id,
                    player1_type, player2_type,
                    start_time
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING game_id;
                """,
                (
                    "tictactoe",
                    self.ai_x_id, self.ai_o_id,
                    "ai", "ai",
                    datetime.utcnow()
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
        db_game_id = self._get_or_create_game(ext_game_id)

        move_number: int = move_data["move_number"]
        player_token: str = move_data["player"]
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
                    created_at
                )
                VALUES (
                    %s, %s, NULL, %s,
                    %s, %s, %s,
                    %s, %s, %s,
                    %s, %s,
                    %s, %s
                );
                """,
                (
                    db_game_id,
                    move_number,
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
