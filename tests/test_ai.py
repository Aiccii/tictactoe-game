"""
Comprehensive tests for TicTacToe AI components.

Tests:
- MCTS algorithm
- AI player with different difficulties
- Dynamic difficulty adjustment
- Self-play system
- Logging adapter
"""

import pytest
from tictactoe import GameState
from tictactoe.ai import (
    MCTS,
    MCTSConfig,
    TicTacToeAI,
    DifficultyManager,
    PlayerStats,
    SelfPlayManager,
    InMemoryLoggingService,
    get_difficulty_config,
    generate_dataset
)


class TestMCTS:
    """Test MCTS algorithm."""

    def test_mcts_initialization(self):
        """Test MCTS can be initialized."""
        config = MCTSConfig(iterations=100)
        mcts = MCTS(config)
        assert mcts.config.iterations == 100

    def test_mcts_returns_legal_move(self):
        """Test MCTS returns a legal move."""
        state = GameState()
        config = MCTSConfig(iterations=50)
        mcts = MCTS(config)

        move = mcts.search(state)

        assert move in state.legal_moves()

    def test_mcts_finds_winning_move(self):
        """Test MCTS finds immediate winning move."""
        # X _ _
        # X _ _
        # _ _ _
        # X should play (3, 1) to win
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(1, 2)  # O
        state = state.make_move(2, 1)  # X
        state = state.make_move(2, 2)  # O

        # X should find winning move at (3, 1)
        config = MCTSConfig(iterations=200)
        mcts = MCTS(config)
        move = mcts.search(state)

        assert move == (3, 1), "MCTS should find winning move"

    def test_mcts_blocks_opponent_win(self):
        """Test MCTS blocks opponent's winning move."""
        # O O _
        # X X _
        # _ _ _
        # X should block at (1, 3) or play winning move at (2, 3)
        state = GameState()
        state = state.make_move(2, 1)  # X
        state = state.make_move(1, 1)  # O
        state = state.make_move(2, 2)  # X
        state = state.make_move(1, 2)  # O

        # O has two in a row at (1,1) and (1,2)
        # X should either block at (1, 3) or win at (2, 3)
        config = MCTSConfig(iterations=500)
        mcts = MCTS(config)
        move = mcts.search(state)

        # MCTS should choose a smart move (block or win)
        assert move in [(1, 3), (2, 3)], "MCTS should play strategically"

    def test_mcts_statistics(self):
        """Test MCTS provides move statistics."""
        state = GameState()
        config = MCTSConfig(iterations=100)
        mcts = MCTS(config)

        mcts.search(state)
        stats = mcts.get_move_statistics()

        assert len(stats) > 0
        assert all("visits" in s for s in stats.values())
        assert all("win_rate" in s for s in stats.values())


class TestDifficulties:
    """Test difficulty configurations."""

    def test_all_difficulties_exist(self):
        """Test all difficulty levels are defined."""
        levels = ["random", "beginner", "intermediate", "advanced", "expert"]
        for level in levels:
            config = get_difficulty_config(level)
            assert config is not None

    def test_difficulty_progression(self):
        """Test difficulty increases in strength."""
        beginner = get_difficulty_config("beginner")
        intermediate = get_difficulty_config("intermediate")
        advanced = get_difficulty_config("advanced")
        expert = get_difficulty_config("expert")

        # Iterations should increase
        assert beginner.iterations < intermediate.iterations
        assert intermediate.iterations < advanced.iterations
        assert advanced.iterations < expert.iterations

        # Epsilon should decrease
        assert beginner.epsilon > intermediate.epsilon
        assert intermediate.epsilon > advanced.epsilon
        assert expert.epsilon == 0.0

    def test_invalid_difficulty_raises(self):
        """Test invalid difficulty level raises error."""
        with pytest.raises(ValueError):
            get_difficulty_config("impossible")


class TestAIPlayer:
    """Test AI player wrapper."""

    def test_ai_initialization(self):
        """Test AI can be initialized with difficulty."""
        ai = TicTacToeAI("beginner")
        assert ai.difficulty == "beginner"

    def test_ai_chooses_legal_move(self):
        """Test AI always chooses legal moves."""
        state = GameState()
        ai = TicTacToeAI("intermediate")

        move = ai.choose_move(state)

        assert move in state.legal_moves()

    def test_random_ai_is_random(self):
        """Test random AI produces varied moves."""
        state = GameState()
        moves = set()

        for _ in range(20):
            ai = TicTacToeAI("random")
            move = ai.choose_move(state)
            moves.add(move)

        # Should have explored multiple moves
        assert len(moves) > 1

    def test_expert_ai_finds_best_move(self):
        """Test expert AI finds winning move."""
        # X X _
        # O O _
        # _ _ _
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(2, 1)  # O
        state = state.make_move(1, 2)  # X
        state = state.make_move(2, 2)  # O

        ai = TicTacToeAI("expert")
        move = ai.choose_move(state)

        # Should play winning move at (1, 3)
        assert move == (1, 3)

    def test_ai_provides_statistics(self):
        """Test AI provides move statistics."""
        state = GameState()
        ai = TicTacToeAI("intermediate")

        ai.choose_move(state)
        stats = ai.get_move_stats()

        assert stats is not None
        assert "move" in stats

    def test_ai_no_legal_moves_raises(self):
        """Test AI raises error when no legal moves."""
        # Create finished game
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(2, 1)  # O
        state = state.make_move(1, 2)  # X
        state = state.make_move(2, 2)  # O
        state = state.make_move(1, 3)  # X wins

        ai = TicTacToeAI("intermediate")

        with pytest.raises(ValueError):
            ai.choose_move(state)


class TestDifficultyManager:
    """Test dynamic difficulty adjustment."""

    def test_manager_initialization(self):
        """Test difficulty manager can be initialized."""
        manager = DifficultyManager()
        assert manager.current_difficulty == "intermediate"

    def test_difficulty_increases_on_high_win_rate(self):
        """Test difficulty increases when player wins too much."""
        manager = DifficultyManager(initial_difficulty="beginner")
        stats = PlayerStats()

        # Player wins 8 out of 10 games
        for _ in range(8):
            stats.add_game_result("win")
        for _ in range(2):
            stats.add_game_result("loss")

        new_difficulty = manager.get_difficulty(stats)

        assert new_difficulty == "intermediate"  # Should increase from beginner

    def test_difficulty_decreases_on_low_win_rate(self):
        """Test difficulty decreases when player loses too much."""
        manager = DifficultyManager(initial_difficulty="advanced")
        stats = PlayerStats()

        # Player loses 8 out of 10 games
        for _ in range(2):
            stats.add_game_result("win")
        for _ in range(8):
            stats.add_game_result("loss")

        new_difficulty = manager.get_difficulty(stats)

        assert new_difficulty == "intermediate"  # Should decrease from advanced

    def test_difficulty_stable_on_balanced_win_rate(self):
        """Test difficulty stays same with balanced performance."""
        manager = DifficultyManager(initial_difficulty="intermediate")
        stats = PlayerStats()

        # Player has 50% win rate
        for _ in range(5):
            stats.add_game_result("win")
        for _ in range(5):
            stats.add_game_result("loss")

        new_difficulty = manager.get_difficulty(stats)

        assert new_difficulty == "intermediate"  # Should stay the same

    def test_min_games_before_adjust(self):
        """Test difficulty doesn't adjust before minimum games."""
        manager = DifficultyManager(
            initial_difficulty="intermediate",
            min_games_before_adjust=5
        )
        stats = PlayerStats()

        # Only 2 games (below minimum)
        stats.add_game_result("win")
        stats.add_game_result("win")

        difficulty = manager.get_difficulty(stats)

        assert difficulty == "intermediate"  # Should not change

    def test_force_difficulty(self):
        """Test manually setting difficulty."""
        manager = DifficultyManager()
        manager.force_difficulty("expert")

        assert manager.current_difficulty == "expert"


class TestPlayerStats:
    """Test player statistics tracking."""

    def test_stats_initialization(self):
        """Test player stats initialize correctly."""
        stats = PlayerStats()
        assert stats.games_played == 0
        assert stats.win_rate == 0.0

    def test_add_game_result(self):
        """Test adding game results updates stats."""
        stats = PlayerStats()

        stats.add_game_result("win")
        assert stats.wins == 1
        assert stats.games_played == 1

        stats.add_game_result("loss")
        assert stats.losses == 1
        assert stats.games_played == 2

        stats.add_game_result("draw")
        assert stats.draws == 1
        assert stats.games_played == 3

    def test_win_rate_calculation(self):
        """Test win rate is calculated correctly."""
        stats = PlayerStats()

        stats.add_game_result("win")
        stats.add_game_result("win")
        stats.add_game_result("loss")
        stats.add_game_result("loss")

        assert stats.win_rate == 0.5

    def test_recent_games_tracking(self):
        """Test recent games are tracked."""
        stats = PlayerStats()

        for _ in range(5):
            stats.add_game_result("win")

        assert len(stats.recent_games) == 5
        assert all(r == "win" for r in stats.recent_games)


class TestSelfPlay:
    """Test self-play system."""

    def test_self_play_game_completes(self):
        """Test self-play game completes successfully."""
        manager = SelfPlayManager("intermediate", "intermediate")
        logs = manager.generate_games(num_games=1)

        assert len(logs) > 0
        assert manager.games_played == 1

    def test_self_play_generates_multiple_games(self):
        """Test generating multiple self-play games."""
        manager = SelfPlayManager("beginner", "beginner")
        logs = manager.generate_games(num_games=5)

        stats = manager.get_statistics()

        assert stats["games_played"] == 5
        assert stats["total_moves"] > 0

    def test_self_play_logs_contain_required_fields(self):
        """Test self-play logs have all required fields."""
        manager = SelfPlayManager("intermediate", "intermediate")
        logs = manager.generate_games(num_games=1)

        assert len(logs) > 0
        first_log = logs[0]

        required_fields = [
            "game_id",
            "move_number",
            "player",
            "board_state",
            "legal_moves",
            "chosen_move",
            "timestamp"
        ]

        for field in required_fields:
            assert field in first_log, f"Missing field: {field}"

    def test_expert_self_play_produces_quality_games(self):
        """Test expert self-play produces complete games."""
        manager = SelfPlayManager("expert", "expert")
        logs = manager.generate_games(num_games=3)

        stats = manager.get_statistics()

        # All games should complete
        assert stats["games_played"] == 3

        # Should have wins/draws (expert vs expert)
        total_results = stats["x_wins"] + stats["o_wins"] + stats["draws"]
        assert total_results == 3


class TestLogging:
    """Test logging adapter."""

    def test_in_memory_logging(self):
        """Test in-memory logging service."""
        service = InMemoryLoggingService()

        move_data = {
            "game_id": "test-123",
            "move_number": 0,
            "player": "X",
            "chosen_move": (1, 1)
        }

        service.log_move(move_data)

        logs = service.get_logs()
        assert len(logs) == 1
        assert logs[0]["game_id"] == "test-123"

    def test_batch_logging(self):
        """Test batch logging."""
        service = InMemoryLoggingService()

        moves = [
            {"game_id": "test", "move_number": i}
            for i in range(5)
        ]

        service.log_batch(moves)

        assert len(service.get_logs()) == 5

    def test_get_game_logs(self):
        """Test filtering logs by game ID."""
        service = InMemoryLoggingService()

        service.log_move({"game_id": "game1", "move_number": 0})
        service.log_move({"game_id": "game1", "move_number": 1})
        service.log_move({"game_id": "game2", "move_number": 0})

        game1_logs = service.get_game_logs("game1")

        assert len(game1_logs) == 2


class TestIntegration:
    """Integration tests combining multiple components."""

    def test_full_ai_game(self):
        """Test complete game with AI players."""
        state = GameState()
        ai_x = TicTacToeAI("intermediate")
        ai_o = TicTacToeAI("intermediate")

        moves_made = 0
        max_moves = 9

        while state.game_status == "ongoing" and moves_made < max_moves:
            current_ai = ai_x if state.current_player == "X" else ai_o
            move = current_ai.choose_move(state)
            state = state.make_move(move[0], move[1])
            moves_made += 1

        # Game should reach terminal state
        assert state.game_status in ["win", "draw"]

    def test_ai_with_logging(self):
        """Test AI with logging integration."""
        service = InMemoryLoggingService()
        state = GameState()
        ai = TicTacToeAI("intermediate")

        move = ai.choose_move(state)

        # Manually log (would be done by game engine)
        move_log = {
            "game_id": "test",
            "move_number": 0,
            "player": state.current_player,
            "chosen_move": move,
            "board_state": state.serialize()
        }
        service.log_move(move_log)

        logs = service.get_logs()
        assert len(logs) == 1
        assert logs[0]["chosen_move"] == move


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
