"""Game service with PostgreSQL persistence."""
import uuid
import time
from datetime import datetime
from typing import Optional, Literal, TYPE_CHECKING
import psycopg2
from psycopg2.extras import RealDictCursor
import json

from tictactoe import GameState
from tictactoe.ai import TicTacToeAI, create_ai, MLPlayer, MLServiceError
from tictactoe.ai.difficulty_manager import DifficultyManager, PlayerStats
from ..config import settings

if TYPE_CHECKING:
    from ..models.requests import PlayerInfo


class GameNotFoundError(Exception):
    """Raised when a game is not found."""
    pass


class InvalidMoveError(Exception):
    """Raised when an invalid move is attempted."""
    def __init__(self, message: str, legal_moves: list[tuple[int, int]]):
        super().__init__(message)
        self.legal_moves = legal_moves


class MLServiceUnavailableError(Exception):
    """Raised when ML service is unavailable."""
    pass


class GameService:
    """Service for managing TicTacToe games with PostgreSQL storage."""

    def _convert_status(self, game_status: str, winner: Optional[str]) -> str:
        """Convert engine status to API status format."""
        if game_status == "ongoing":
            return "ongoing"
        elif game_status == "draw":
            return "draw"
        elif game_status == "win":
            return "x_wins" if winner == "X" else "o_wins"
        return game_status  # fallback

    def __init__(self, db_host: str, db_port: int, db_name: str, db_user: str, db_password: str):
        """
        Initialize game service.

        Args:
            db_host: Database host
            db_port: Database port
            db_name: Database name
            db_user: Database user
            db_password: Database password
        """
        self.db_host = db_host
        self.db_port = db_port
        self.db_name = db_name
        self.db_user = db_user
        self.db_password = db_password

    def _convert_board_to_api_format(self, board_state) -> list[list[Optional[str]]]:
        """Convert internal board format to API format (None instead of space)."""
        return [
            [None if cell == " " else cell for cell in row]
            for row in board_state
        ]

    def _get_ml_player(self) -> MLPlayer:
        """Get ML player instance."""
        return MLPlayer(
            base_url=settings.ml_service_url,
            timeout=settings.ml_service_timeout
        )

    def ml_health_check(self) -> dict:
        """Check ML service availability."""
        ml_player = self._get_ml_player()
        return {
            "ml_service_available": ml_player.health_check(),
            "ml_service_url": settings.ml_service_url
        }

    def _get_db_connection(self):
        """Get a database connection."""
        return psycopg2.connect(
            host=self.db_host,
            port=self.db_port,
            dbname=self.db_name,
            user=self.db_user,
            password=self.db_password
        )

    def _get_or_create_player(self, conn, username: str, player_type: str, skill_level: Optional[int] = None) -> int:
        """Get or create a player and return player_id."""
        cursor = conn.cursor()

        # Try to find existing player
        cursor.execute(
            "SELECT player_id FROM players WHERE username = %s AND player_type = %s",
            (username, player_type)
        )

        result = cursor.fetchone()
        if result:
            return result[0]

        # Create new player
        cursor.execute(
            """
            INSERT INTO players (username, player_type, skill_level)
            VALUES (%s, %s, %s)
            RETURNING player_id
            """,
            (username, player_type, skill_level)
        )
        player_id = cursor.fetchone()[0]
        conn.commit()
        return player_id

    def _convert_player_info_to_stats(self, player_info: Optional["PlayerInfo"]) -> Optional[PlayerStats]:
        """
        Convert PlayerInfo from API request to PlayerStats for difficulty manager.

        Args:
            player_info: PlayerInfo from request

        Returns:
            PlayerStats object or None
        """
        if player_info is None:
            return None

        return PlayerStats(
            games_played=player_info.games_played,
            wins=player_info.wins,
            losses=player_info.losses,
            draws=player_info.draws
        )

    def create_game(
        self,
        mode: Literal["pvp", "pvai", "pvml"],
        player_symbol: Literal["X", "O"],
        ai_difficulty: Optional[str] = None,
        adaptive_difficulty: bool = False,
        player1_info: Optional["PlayerInfo"] = None,
        player2_info: Optional["PlayerInfo"] = None
    ) -> dict:
        """
        Create a new game and store it in the database.

        Args:
            mode: Game mode (pvp, pvai, or pvml)
            player_symbol: Symbol for the human player
            ai_difficulty: AI difficulty level (for pvai mode, ignored if adaptive_difficulty is True or pvml mode)
            adaptive_difficulty: Whether to use adaptive difficulty
            player1_info: Player 1 information (for adaptive difficulty)
            player2_info: Player 2 information (for adaptive difficulty in pvp mode)

        Returns:
            Dictionary with game information

        Raises:
            MLServiceUnavailableError: If mode is pvml and ML service is unavailable
        """
        game_uuid = str(uuid.uuid4())
        game_state = GameState()

        # For pvml mode, check ML service availability first
        ml_player = None
        if mode == "pvml":
            ml_player = self._get_ml_player()
            if not ml_player.health_check():
                raise MLServiceUnavailableError(
                    f"ML service at {settings.ml_service_url} is not available"
                )

        # Determine actual difficulty to use (only for pvai)
        # If adaptive or not specified, default to "intermediate" as base
        base_difficulty = "intermediate" if (ai_difficulty == "adaptive" or ai_difficulty is None) else ai_difficulty
        actual_difficulty = base_difficulty if mode == "pvai" else None

        # If adaptive difficulty is enabled, calculate difficulty based on player stats
        if adaptive_difficulty and mode == "pvai":
            if player1_info is None:
                raise ValueError("player1_info is required when adaptive_difficulty is True")

            # Convert player info to PlayerStats
            player_stats = self._convert_player_info_to_stats(player1_info)

            # Create difficulty manager and get recommended difficulty
            difficulty_manager = DifficultyManager(initial_difficulty=base_difficulty)
            actual_difficulty = difficulty_manager.get_difficulty(player_stats)

        # Create AI if needed
        ai = None
        ai_symbol = None
        if mode == "pvai":
            ai_symbol = "O" if player_symbol == "X" else "X"
            ai = create_ai(actual_difficulty)
        elif mode == "pvml":
            ai_symbol = "O" if player_symbol == "X" else "X"
            # ml_player already created above

        # Store in database
        conn = self._get_db_connection()
        try:
            # Get or create player IDs
            # Use username from player_info if available, otherwise use default
            player1_username = player1_info.username if player1_info and player1_info.username else "Player1"
            player2_username = player2_info.username if player2_info and player2_info.username else "Player2"

            human_player_id = self._get_or_create_player(conn, player1_username, "human")

            if mode == "pvai":
                ai_player_id = self._get_or_create_player(
                    conn,
                    f"AI-{actual_difficulty}",
                    "ai",
                    skill_level=self._difficulty_to_skill_level(actual_difficulty)
                )
            elif mode == "pvml":
                ai_player_id = self._get_or_create_player(
                    conn,
                    "ML-neural-network",
                    "ml",
                    skill_level=5  # ML is considered expert level
                )
            else:
                # PvP mode - create second human player
                ai_player_id = self._get_or_create_player(conn, player2_username, "human")

            # Determine player1 and player2 based on symbols
            # X always goes first, so X is player1
            if player_symbol == "X":
                player1_id = human_player_id
                player2_id = ai_player_id
                player1_type = "human"
                player2_type = "ai" if mode == "pvai" else ("ml" if mode == "pvml" else "human")
            else:
                player1_id = ai_player_id
                player2_id = human_player_id
                player1_type = "ai" if mode == "pvai" else ("ml" if mode == "pvml" else "human")
                player2_type = "human"

            # Create game record WITH UUID
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO games (
                    game_uuid, game_type, player1_id, player2_id,
                    player1_type, player2_type
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING game_id
                """,
                (game_uuid, "tictactoe", player1_id, player2_id, player1_type, player2_type)
            )
            db_game_id = cursor.fetchone()[0]

            # Store initial game state
            cursor.execute(
                """
                INSERT INTO game_states (
                    game_id, move_number, state_json,
                    evaluation_score, legal_moves, is_terminal
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    db_game_id, 0, json.dumps(game_state.serialize()),
                    0.0, json.dumps(game_state.legal_moves()), False
                )
            )

            conn.commit()

            # If AI plays first (player chose O), make AI move
            ai_first_move = None
            if mode == "pvai" and ai_symbol == "X":
                start_time = time.time()
                move = ai.choose_move(game_state)
                think_time_ms = int((time.time() - start_time) * 1000)

                game_state = game_state.make_move(move[0], move[1])

                # Log AI move
                self._log_move(
                    conn, db_game_id, game_state, move[0], move[1],
                    player1_id, "X", actual_difficulty, think_time_ms
                )

                ai_first_move = {
                    "row": move[0],
                    "col": move[1],
                    "think_time_ms": think_time_ms
                }
            elif mode == "pvml" and ai_symbol == "X":
                # ML plays first
                try:
                    start_time = time.time()
                    move = ml_player.choose_move(game_state)
                    think_time_ms = int((time.time() - start_time) * 1000)

                    game_state = game_state.make_move(move[0], move[1])

                    # Log ML move
                    self._log_move(
                        conn, db_game_id, game_state, move[0], move[1],
                        player1_id, "X", "ml", think_time_ms
                    )

                    ai_first_move = {
                        "row": move[0],
                        "col": move[1],
                        "think_time_ms": think_time_ms
                    }
                except MLServiceError as e:
                    raise MLServiceUnavailableError(str(e))

            return {
                "game_id": game_uuid,
                "mode": mode,
                "player_symbol": player_symbol,
                "ai_symbol": ai_symbol,
                "ai_difficulty": "adaptive" if adaptive_difficulty else actual_difficulty,
                "board": self._convert_board_to_api_format(game_state.board_state),
                "current_player": game_state.current_player,
                "status": self._convert_status(game_state.game_status, game_state.winner),
                "game_over": game_state.game_status != "ongoing",
                "winner": game_state.winner,
                "winning_line": None,
                "created_at": datetime.now(),
                "ai_first_move": ai_first_move,
                "ai_instance": ai  # Keep AI instance for later use (None for pvml)
            }
        finally:
            conn.close()

    def _difficulty_to_skill_level(self, difficulty: Optional[str]) -> int:
        """Convert difficulty string to skill level number."""
        mapping = {
            "random": 1,
            "beginner": 2,
            "intermediate": 3,
            "advanced": 4,
            "expert": 5
        }
        return mapping.get(difficulty or "intermediate", 3)

    def _log_move(
        self,
        conn,
        db_game_id: int,
        game_state: GameState,
        row: int,
        col: int,
        player_id: int,
        player_token: str,
        difficulty: Optional[str],
        think_time_ms: int
    ):
        """Log a move to the database."""
        cursor = conn.cursor()

        # Get previous state for board_state_before
        cursor.execute(
            """
            SELECT state_json FROM game_states
            WHERE game_id = %s
            ORDER BY move_number DESC
            LIMIT 1
            """,
            (db_game_id,)
        )
        prev_state_row = cursor.fetchone()
        prev_state = json.loads(prev_state_row[0]) if prev_state_row else game_state.serialize()

        move_number = game_state.turn_number

        # Insert move record
        cursor.execute(
            """
            INSERT INTO moves (
                game_id, move_number, player_id, player_token,
                board_state_before, board_state_after,
                chosen_move_row, chosen_move_col,
                legal_moves, difficulty, move_time_ms
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                db_game_id,
                move_number,
                player_id,
                player_token,
                json.dumps(prev_state),
                json.dumps(game_state.serialize()),
                row,
                col,
                json.dumps(game_state.legal_moves()),
                difficulty,
                think_time_ms
            )
        )

        # Update game state
        cursor.execute(
            """
            INSERT INTO game_states (
                game_id, move_number, state_json,
                evaluation_score, legal_moves, is_terminal, winner_token
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                db_game_id, move_number, json.dumps(game_state.serialize()),
                0.0, json.dumps(game_state.legal_moves()),
                game_state.game_status != "ongoing",
                game_state.winner
            )
        )

        # Update total moves in games table
        cursor.execute(
            """
            UPDATE games
            SET total_moves = %s
            WHERE game_id = %s
            """,
            (move_number, db_game_id)
        )

        conn.commit()

    def get_game(self, game_uuid: str) -> dict:
        """
        Get a game by UUID from the database.

        Args:
            game_uuid: UUID of the game

        Returns:
            Dictionary with game information

        Raises:
            GameNotFoundError: If game not found
        """
        conn = self._get_db_connection()
        try:
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            # Get game info BY UUID
            cursor.execute(
                """
                SELECT g.*,
                       p1.username as player1_name, p1.player_type as p1_type,
                       p2.username as player2_name, p2.player_type as p2_type
                FROM games g
                LEFT JOIN players p1 ON g.player1_id = p1.player_id
                LEFT JOIN players p2 ON g.player2_id = p2.player_id
                WHERE g.game_uuid = %s
                """,
                (game_uuid,)
            )
            game = cursor.fetchone()

            if not game:
                raise GameNotFoundError(f"Game {game_uuid} not found")

            # Get latest game state
            cursor.execute(
                """
                SELECT state_json, move_number
                FROM game_states
                WHERE game_id = %s
                ORDER BY move_number DESC
                LIMIT 1
                """,
                (game["game_id"],)
            )
            state_row = cursor.fetchone()

            if not state_row:
                game_state = GameState()
            else:
                # state_json might already be a dict if it's JSONB
                state_data = state_row["state_json"]
                if isinstance(state_data, str):
                    state_data = json.loads(state_data)
                game_state = GameState.deserialize(json.dumps(state_data))

            # Determine mode and player info
            if game["p1_type"] == "ml" or game["p2_type"] == "ml":
                mode = "pvml"
            elif game["p1_type"] == "ai" or game["p2_type"] == "ai":
                mode = "pvai"
            else:
                mode = "pvp"

            player_symbol = "X" if game["p1_type"] == "human" else "O"
            ai_symbol = "X" if game["p1_type"] in ("ai", "ml") else ("O" if game["p2_type"] in ("ai", "ml") else None)

            # Get AI difficulty from player name if applicable
            ai_difficulty = None
            if mode == "pvai":
                ai_player_name = game["player1_name"] if game["p1_type"] == "ai" else game["player2_name"]
                if ai_player_name and ai_player_name.startswith("AI-"):
                    ai_difficulty = ai_player_name.split("AI-")[1]

            return {
                "game_id": game_uuid,
                "mode": mode,
                "player_symbol": player_symbol,
                "ai_symbol": ai_symbol,
                "ai_difficulty": ai_difficulty,
                "board": self._convert_board_to_api_format(game_state.board_state),
                "current_player": game_state.current_player,
                "status": self._convert_status(game_state.game_status, game_state.winner),
                "game_over": game_state.game_status != "ongoing",
                "winner": game_state.winner,
                "winning_line": None,
                "created_at": game["start_time"]
            }
        finally:
            conn.close()

    def make_move(self, game_uuid: str, row: int, col: int) -> dict:
        """
        Make a move in a game. If in pvai mode, AI will automatically respond.

        Args:
            game_uuid: UUID of the game
            row: Row number (1-3)
            col: Column number (1-3)

        Returns:
            Dictionary with move results and updated game state

        Raises:
            GameNotFoundError: If game not found
            InvalidMoveError: If move is not legal
        """
        # Get current game state
        game_info = self.get_game(game_uuid)

        # Reconstruct game state from board (convert None back to " ")
        board_for_deserialize = [
            [" " if cell is None else cell for cell in row]
            for row in game_info["board"]
        ]
        game_state = GameState.deserialize(json.dumps({
            "board_state": board_for_deserialize,
            "current_player": game_info["current_player"],
            "game_status": game_info["status"],
            "turn_number": sum(1 for r in game_info["board"] for c in r if c is not None),
            "move_history": [],
            "winner": game_info["winner"]
        }))

        # Validate move
        if (row, col) not in game_state.legal_moves():
            raise InvalidMoveError(
                f"Square ({row}, {col}) is not a valid move",
                game_state.legal_moves()
            )

        # Make human move
        start_time = time.time()
        game_state = game_state.make_move(row, col)
        think_time_ms = int((time.time() - start_time) * 1000)

        # Get DB game ID and player IDs
        conn = self._get_db_connection()

        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT game_id, player1_id, player2_id, player1_type, player2_type FROM games WHERE game_uuid = %s",
                (game_uuid,)
            )
            game_row = cursor.fetchone()

            if not game_row:
                raise GameNotFoundError(f"Game {game_uuid} not found")

            db_game_id = game_row[0]

            # Determine which player made the move
            if game_info["player_symbol"] == "X":
                human_player_id = game_row[1]  # player1
                ai_player_id = game_row[2]  # player2
            else:
                human_player_id = game_row[2]  # player2
                ai_player_id = game_row[1]  # player1

            # Log human move
            self._log_move(
                conn, db_game_id, game_state, row, col,
                human_player_id, game_info["player_symbol"], None, think_time_ms
            )

            response = {
                "human_move": {
                    "row": row,
                    "col": col,
                    "think_time_ms": think_time_ms
                },
                "board": self._convert_board_to_api_format(game_state.board_state),
                "current_player": game_state.current_player,
                "status": self._convert_status(game_state.game_status, game_state.winner),
                "game_over": game_state.game_status != "ongoing",
                "winner": game_state.winner,
                "winning_line": None,
                "ai_move": None
            }

            # Update game result if over
            if game_state.game_status != "ongoing":
                cursor.execute(
                    """
                    UPDATE games
                    SET game_result = %s, end_time = %s
                    WHERE game_id = %s
                    """,
                    (self._convert_status(game_state.game_status, game_state.winner), datetime.now(), db_game_id)
                )
                conn.commit()
                return response

            # If AI's turn, make AI move
            if game_info["mode"] == "pvai":
                ai = create_ai(game_info["ai_difficulty"])

                ai_start_time = time.time()
                ai_move = ai.choose_move(game_state)
                ai_think_time_ms = int((time.time() - ai_start_time) * 1000)

                game_state = game_state.make_move(ai_move[0], ai_move[1])

                # Log AI move
                self._log_move(
                    conn, db_game_id, game_state, ai_move[0], ai_move[1],
                    ai_player_id, game_info["ai_symbol"], game_info["ai_difficulty"], ai_think_time_ms
                )

                response["ai_move"] = {
                    "row": ai_move[0],
                    "col": ai_move[1],
                    "think_time_ms": ai_think_time_ms
                }
                response["board"] = self._convert_board_to_api_format(game_state.board_state)
                response["current_player"] = game_state.current_player
                response["status"] = self._convert_status(game_state.game_status, game_state.winner)
                response["game_over"] = game_state.game_status != "ongoing"
                response["winner"] = game_state.winner

                # Update game result if over
                if game_state.game_status != "ongoing":
                    cursor.execute(
                        """
                        UPDATE games
                        SET game_result = %s, end_time = %s
                        WHERE game_id = %s
                        """,
                        (self._convert_status(game_state.game_status, game_state.winner), datetime.now(), db_game_id)
                    )
                    conn.commit()

            elif game_info["mode"] == "pvml":
                # ML service makes the move
                ml_player = self._get_ml_player()

                try:
                    ai_start_time = time.time()
                    ai_move = ml_player.choose_move(game_state)
                    ai_think_time_ms = int((time.time() - ai_start_time) * 1000)

                    game_state = game_state.make_move(ai_move[0], ai_move[1])

                    # Log ML move
                    self._log_move(
                        conn, db_game_id, game_state, ai_move[0], ai_move[1],
                        ai_player_id, game_info["ai_symbol"], "ml", ai_think_time_ms
                    )

                    response["ai_move"] = {
                        "row": ai_move[0],
                        "col": ai_move[1],
                        "think_time_ms": ai_think_time_ms
                    }
                    response["board"] = self._convert_board_to_api_format(game_state.board_state)
                    response["current_player"] = game_state.current_player
                    response["status"] = self._convert_status(game_state.game_status, game_state.winner)
                    response["game_over"] = game_state.game_status != "ongoing"
                    response["winner"] = game_state.winner

                    # Update game result if over
                    if game_state.game_status != "ongoing":
                        cursor.execute(
                            """
                            UPDATE games
                            SET game_result = %s, end_time = %s
                            WHERE game_id = %s
                            """,
                            (self._convert_status(game_state.game_status, game_state.winner), datetime.now(), db_game_id)
                        )
                        conn.commit()
                except MLServiceError as e:
                    raise MLServiceUnavailableError(str(e))

            return response
        finally:
            conn.close()

    def delete_game(self, game_uuid: str):
        """
        Delete a game from the database.

        Args:
            game_uuid: UUID of the game

        Raises:
            GameNotFoundError: If game not found
        """
        conn = self._get_db_connection()
        try:
            cursor = conn.cursor()

            # Check if game exists and get game_id
            cursor.execute(
                "SELECT game_id FROM games WHERE game_uuid = %s",
                (game_uuid,)
            )
            result = cursor.fetchone()

            if not result:
                raise GameNotFoundError(f"Game {game_uuid} not found")

            db_game_id = result[0]

            # Delete (CASCADE will handle related records)
            cursor.execute("DELETE FROM games WHERE game_id = %s", (db_game_id,))

            conn.commit()
        finally:
            conn.close()

    def list_games(self, status: Optional[str] = None) -> list[dict]:
        """
        List all games from database, optionally filtered by status.

        Args:
            status: Optional status filter (ongoing, x_wins, o_wins, draw)

        Returns:
            List of game summaries
        """
        conn = self._get_db_connection()
        try:
            cursor = conn.cursor(cursor_factory=RealDictCursor)

            # Build query based on status filter
            if status:
                cursor.execute(
                    """
                    SELECT g.game_uuid, g.game_result, g.start_time,
                           p1.player_type as p1_type, p2.player_type as p2_type
                    FROM games g
                    LEFT JOIN players p1 ON g.player1_id = p1.player_id
                    LEFT JOIN players p2 ON g.player2_id = p2.player_id
                    WHERE g.game_result = %s
                    ORDER BY g.start_time DESC
                    """,
                    (status,)
                )
            else:
                cursor.execute(
                    """
                    SELECT g.game_uuid, g.game_result, g.start_time,
                           p1.player_type as p1_type, p2.player_type as p2_type
                    FROM games g
                    LEFT JOIN players p1 ON g.player1_id = p1.player_id
                    LEFT JOIN players p2 ON g.player2_id = p2.player_id
                    WHERE g.game_uuid IS NOT NULL
                    ORDER BY g.start_time DESC
                    """
                )

            games = cursor.fetchall()

            result = []
            for game in games:
                # Get latest state for current_player
                cursor.execute(
                    """
                    SELECT gs.state_json
                    FROM game_states gs
                    JOIN games g ON gs.game_id = g.game_id
                    WHERE g.game_uuid = %s
                    ORDER BY gs.move_number DESC
                    LIMIT 1
                    """,
                    (game["game_uuid"],)
                )
                state_row = cursor.fetchone()

                if state_row:
                    # state_json might already be a dict if it's JSONB
                    state_data = state_row["state_json"]
                    if isinstance(state_data, str):
                        state_data = json.loads(state_data)
                    game_state = GameState.deserialize(json.dumps(state_data))
                    current_player = game_state.current_player
                else:
                    current_player = "X"

                if game["p1_type"] == "ml" or game["p2_type"] == "ml":
                    mode = "pvml"
                elif game["p1_type"] == "ai" or game["p2_type"] == "ai":
                    mode = "pvai"
                else:
                    mode = "pvp"

                result.append({
                    "game_id": game["game_uuid"],
                    "mode": mode,
                    "status": game["game_result"] if game["game_result"] else "ongoing",
                    "current_player": current_player,
                    "created_at": game["start_time"]
                })

            return result
        finally:
            conn.close()

    def get_board(self, game_uuid: str) -> dict:
        """
        Get just the board state for a game.

        Args:
            game_uuid: UUID of the game

        Returns:
            Dictionary with board state

        Raises:
            GameNotFoundError: If game not found
        """
        game_info = self.get_game(game_uuid)

        # Calculate legal moves from board
        legal_moves = [(r+1, c+1) for r in range(3) for c in range(3) if game_info["board"][r][c] is None]

        return {
            "board": game_info["board"],
            "current_player": game_info["current_player"],
            "status": game_info["status"],  # Already converted in get_game
            "legal_moves": legal_moves
        }
