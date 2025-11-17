"""
Comprehensive pytest test suite for TicTacToe engine.
All tests use 1-BASED indexing (1..3) for public API.
"""

import pytest
import json
from tictactoe import GameState


class TestGameStateInitialization:
    """Test initial game state creation."""

    def test_initial_state(self):
        """Test default initialization."""
        state = GameState()

        assert state.current_player == "X"
        assert state.turn_number == 0
        assert state.game_status == "ongoing"
        assert state.winner is None
        assert len(state.move_history) == 0
        assert all(cell == " " for row in state.board_state for cell in row)

    def test_board_dimensions(self):
        """Test board is 3x3."""
        state = GameState()

        assert len(state.board_state) == 3
        assert all(len(row) == 3 for row in state.board_state)

    def test_invalid_board_size(self):
        """Test validation rejects invalid board sizes."""
        with pytest.raises(ValueError, match="Board must be 3x3"):
            GameState(board_state=((" ", " "),))

    def test_invalid_cell_value(self):
        """Test validation rejects invalid cell values."""
        with pytest.raises(ValueError, match="Invalid cell value"):
            GameState(board_state=(
                ("X", "Y", " "),
                (" ", " ", " "),
                (" ", " ", " ")
            ))

    def test_invalid_player(self):
        """Test validation rejects invalid player."""
        with pytest.raises(ValueError, match="Invalid player"):
            GameState(current_player="Z")

    def test_invalid_move_history_coordinates(self):
        """Test validation rejects 0-based coordinates in move_history."""
        with pytest.raises(ValueError, match="1-based coordinates"):
            GameState(
                board_state=(
                    ("X", " ", " "),
                    (" ", " ", " "),
                    (" ", " ", " ")
                ),
                move_history=((0, 0, "X"),)  # 0-based is invalid
            )


class TestLegalMoves:
    """Test legal move generation with 1-based indexing."""

    def test_initial_legal_moves(self):
        """Test all 9 positions are legal initially with 1-based coordinates."""
        state = GameState()
        moves = state.legal_moves()

        assert len(moves) == 9
        assert (1, 1) in moves  # Top-left (1-based)
        assert (3, 3) in moves  # Bottom-right (1-based)
        assert (1, 2) in moves
        assert (2, 2) in moves  # Center

        # Verify NO 0-based coordinates
        assert (0, 0) not in moves
        assert (2, 2) in moves  # This is center in 1-based

        # Verify all moves are in valid 1-based range
        for row, col in moves:
            assert 1 <= row <= 3
            assert 1 <= col <= 3

    def test_legal_moves_after_move(self):
        """Test legal moves decrease after making moves (1-based)."""
        state = GameState()
        state = state.make_move(1, 1)  # Top-left (1-based)
        moves = state.legal_moves()

        assert len(moves) == 8
        assert (1, 1) not in moves
        assert (2, 2) in moves  # Center still available

    def test_no_legal_moves_after_win(self):
        """Test no legal moves after game is won (1-based)."""
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(2, 1)  # O
        state = state.make_move(1, 2)  # X
        state = state.make_move(2, 2)  # O
        state = state.make_move(1, 3)  # X wins (row 1)

        assert state.game_status == "win"
        assert len(state.legal_moves()) == 0

    def test_no_legal_moves_after_draw(self):
        """Test no legal moves after draw (1-based)."""
        state = GameState()
        moves = [(1, 1), (1, 2), (1, 3), (2, 2), (2, 1), (2, 3), (3, 2), (3, 1), (3, 3)]

        for row, col in moves:
            state = state.make_move(row, col)

        assert state.game_status == "draw"
        assert len(state.legal_moves()) == 0


class TestMakingMoves:
    """Test move execution with 1-based indexing."""

    def test_basic_move_top_left(self):
        """Test making a move at top-left (1,1) in 1-based."""
        state = GameState()
        new_state = state.make_move(1, 1)

        # Internal storage is 0-based, so [0][0] should be X
        assert new_state.board_state[0][0] == "X"
        assert new_state.current_player == "O"
        assert new_state.turn_number == 1
        assert len(new_state.move_history) == 1
        assert new_state.move_history[0] == (1, 1, "X")  # 1-based stored

    def test_basic_move_center(self):
        """Test making a move at center (2,2) in 1-based."""
        state = GameState()
        new_state = state.make_move(2, 2)

        # Internal storage: center is [1][1]
        assert new_state.board_state[1][1] == "X"
        assert new_state.current_player == "O"
        assert new_state.turn_number == 1
        assert new_state.move_history[0] == (2, 2, "X")  # 1-based stored

    def test_basic_move_bottom_right(self):
        """Test making a move at bottom-right (3,3) in 1-based."""
        state = GameState()
        new_state = state.make_move(3, 3)

        # Internal storage: bottom-right is [2][2]
        assert new_state.board_state[2][2] == "X"
        assert new_state.current_player == "O"
        assert new_state.move_history[0] == (3, 3, "X")  # 1-based stored

    def test_move_immutability(self):
        """Test original state unchanged after move."""
        state = GameState()
        new_state = state.make_move(1, 1)

        assert state.board_state[0][0] == " "
        assert new_state.board_state[0][0] == "X"
        assert state.turn_number == 0
        assert new_state.turn_number == 1

    def test_alternating_players(self):
        """Test players alternate correctly (1-based)."""
        state = GameState()

        state = state.make_move(1, 1)
        assert state.current_player == "O"

        state = state.make_move(1, 2)
        assert state.current_player == "X"

        state = state.make_move(1, 3)
        assert state.current_player == "O"

    def test_move_out_of_bounds_zero(self):
        """Test 0-based indexing is rejected."""
        state = GameState()

        with pytest.raises(ValueError, match="1..3"):
            state.make_move(0, 1)

        with pytest.raises(ValueError, match="1..3"):
            state.make_move(1, 0)

        with pytest.raises(ValueError, match="1..3"):
            state.make_move(0, 0)

    def test_move_out_of_bounds_high(self):
        """Test indices above 3 are rejected."""
        state = GameState()

        with pytest.raises(ValueError, match="1..3"):
            state.make_move(4, 1)

        with pytest.raises(ValueError, match="1..3"):
            state.make_move(1, 4)

        with pytest.raises(ValueError, match="1..3"):
            state.make_move(5, 5)

    def test_move_out_of_bounds_negative(self):
        """Test negative indices are rejected."""
        state = GameState()

        with pytest.raises(ValueError, match="1..3"):
            state.make_move(-1, 1)

        with pytest.raises(ValueError, match="1..3"):
            state.make_move(1, -1)

    def test_move_to_occupied_cell(self):
        """Test cannot move to occupied cell (1-based)."""
        state = GameState()
        state = state.make_move(2, 2)

        with pytest.raises(ValueError, match="already occupied"):
            state.make_move(2, 2)

    def test_move_after_game_over(self):
        """Test cannot move after game ends (1-based)."""
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(2, 1)  # O
        state = state.make_move(1, 2)  # X
        state = state.make_move(2, 2)  # O
        state = state.make_move(1, 3)  # X wins

        with pytest.raises(ValueError, match="already over"):
            state.make_move(3, 3)

    def test_move_history_tracking(self):
        """Test move history is tracked correctly with 1-based coords."""
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(2, 2)  # O
        state = state.make_move(3, 3)  # X

        assert len(state.move_history) == 3
        assert state.move_history[0] == (1, 1, "X")
        assert state.move_history[1] == (2, 2, "O")
        assert state.move_history[2] == (3, 3, "X")


class TestWinConditions:
    """Test win detection with 1-based indexing."""

    def test_horizontal_win_top(self):
        """Test top row win (row 1 in 1-based)."""
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(2, 1)  # O
        state = state.make_move(1, 2)  # X
        state = state.make_move(2, 2)  # O
        state = state.make_move(1, 3)  # X wins

        assert state.game_status == "win"
        assert state.winner == "X"
        assert state.move_history[-1] == (1, 3, "X")

    def test_horizontal_win_middle(self):
        """Test middle row win (row 2 in 1-based)."""
        state = GameState()
        state = state.make_move(2, 1)  # X
        state = state.make_move(1, 1)  # O
        state = state.make_move(2, 2)  # X
        state = state.make_move(1, 2)  # O
        state = state.make_move(2, 3)  # X wins

        assert state.game_status == "win"
        assert state.winner == "X"

    def test_horizontal_win_bottom(self):
        """Test bottom row win (row 3 in 1-based)."""
        state = GameState()
        state = state.make_move(3, 1)  # X
        state = state.make_move(1, 1)  # O
        state = state.make_move(3, 2)  # X
        state = state.make_move(1, 2)  # O
        state = state.make_move(3, 3)  # X wins

        assert state.game_status == "win"
        assert state.winner == "X"

    def test_vertical_win_left(self):
        """Test left column win (col 1 in 1-based)."""
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(1, 2)  # O
        state = state.make_move(2, 1)  # X
        state = state.make_move(1, 3)  # O
        state = state.make_move(3, 1)  # X wins

        assert state.game_status == "win"
        assert state.winner == "X"

    def test_vertical_win_middle(self):
        """Test middle column win (col 2 in 1-based)."""
        state = GameState()
        state = state.make_move(1, 2)  # X
        state = state.make_move(1, 1)  # O
        state = state.make_move(2, 2)  # X
        state = state.make_move(1, 3)  # O
        state = state.make_move(3, 2)  # X wins

        assert state.game_status == "win"
        assert state.winner == "X"

    def test_vertical_win_right(self):
        """Test right column win (col 3 in 1-based)."""
        state = GameState()
        state = state.make_move(1, 3)  # X
        state = state.make_move(1, 1)  # O
        state = state.make_move(2, 3)  # X
        state = state.make_move(1, 2)  # O
        state = state.make_move(3, 3)  # X wins

        assert state.game_status == "win"
        assert state.winner == "X"

    def test_diagonal_win_main(self):
        """Test main diagonal win (1,1 to 3,3 in 1-based)."""
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(1, 2)  # O
        state = state.make_move(2, 2)  # X
        state = state.make_move(1, 3)  # O
        state = state.make_move(3, 3)  # X wins

        assert state.game_status == "win"
        assert state.winner == "X"

    def test_diagonal_win_anti(self):
        """Test anti-diagonal win (1,3 to 3,1 in 1-based)."""
        state = GameState()
        state = state.make_move(1, 3)  # X
        state = state.make_move(1, 1)  # O
        state = state.make_move(2, 2)  # X
        state = state.make_move(1, 2)  # O
        state = state.make_move(3, 1)  # X wins

        assert state.game_status == "win"
        assert state.winner == "X"

    def test_o_wins(self):
        """Test O player can win (1-based)."""
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(2, 1)  # O
        state = state.make_move(1, 2)  # X
        state = state.make_move(2, 2)  # O
        state = state.make_move(3, 3)  # X
        state = state.make_move(2, 3)  # O wins

        assert state.game_status == "win"
        assert state.winner == "O"


class TestDrawCondition:
    """Test draw detection with 1-based indexing."""

    def test_draw_game(self):
        """Test full board with no winner results in draw (1-based)."""
        state = GameState()

        # X O X
        # X X O
        # O X O
        moves = [
            (1, 1),  # X
            (1, 2),  # O
            (1, 3),  # X
            (2, 2),  # O
            (2, 1),  # X
            (2, 3),  # O
            (3, 2),  # X
            (3, 1),  # O
            (3, 3),  # X
        ]

        for row, col in moves:
            state = state.make_move(row, col)

        assert state.game_status == "draw"
        assert state.winner is None
        assert state.turn_number == 9

        # Verify move history contains 1-based coordinates
        for i, (row, col, player) in enumerate(state.move_history):
            assert 1 <= row <= 3
            assert 1 <= col <= 3
            assert moves[i] == (row, col)

    def test_not_draw_with_empty_cells(self):
        """Test game is ongoing with empty cells and no winner (1-based)."""
        state = GameState()
        state = state.make_move(1, 1)  # X
        state = state.make_move(2, 2)  # O

        assert state.game_status == "ongoing"
        assert state.winner is None


class TestSerialization:
    """Test serialization and deserialization with 1-based coordinates."""

    def test_serialize_initial_state(self):
        """Test serializing initial state."""
        state = GameState()
        json_str = state.serialize()

        data = json.loads(json_str)
        assert data["current_player"] == "X"
        assert data["turn_number"] == 0
        assert data["game_status"] == "ongoing"
        assert data["winner"] is None
        assert len(data["move_history"]) == 0

    def test_deserialize_initial_state(self):
        """Test deserializing initial state."""
        state = GameState()
        json_str = state.serialize()
        restored = GameState.deserialize(json_str)

        assert restored.current_player == state.current_player
        assert restored.turn_number == state.turn_number
        assert restored.board_state == state.board_state
        assert restored.game_status == state.game_status
        assert restored.winner == state.winner

    def test_serialize_in_progress_game_with_1based_moves(self):
        """Test serializing game in progress preserves 1-based move history."""
        state = GameState()
        state = state.make_move(1, 1)  # X at (1,1)
        state = state.make_move(2, 2)  # O at (2,2)
        state = state.make_move(1, 2)  # X at (1,2)

        json_str = state.serialize()
        data = json.loads(json_str)

        assert len(data["move_history"]) == 3
        assert data["move_history"][0] == [1, 1, "X"]  # 1-based
        assert data["move_history"][1] == [2, 2, "O"]  # 1-based
        assert data["move_history"][2] == [1, 2, "X"]  # 1-based

        restored = GameState.deserialize(json_str)

        assert restored.board_state == state.board_state
        assert restored.current_player == state.current_player
        assert restored.turn_number == 3
        assert len(restored.move_history) == 3
        assert restored.move_history[0] == (1, 1, "X")  # 1-based
        assert restored.move_history[1] == (2, 2, "O")  # 1-based
        assert restored.move_history[2] == (1, 2, "X")  # 1-based

    def test_round_trip_preserves_state(self):
        """Test multiple serialize/deserialize cycles preserve state."""
        state = GameState()
        state = state.make_move(2, 2)  # Center (1-based)
        state = state.make_move(1, 1)  # Top-left (1-based)

        # First round trip
        json1 = state.serialize()
        restored1 = GameState.deserialize(json1)

        # Second round trip
        json2 = restored1.serialize()
        restored2 = GameState.deserialize(json2)

        assert state.board_state == restored1.board_state == restored2.board_state
        assert state.move_history == restored1.move_history == restored2.move_history

        # Verify 1-based coordinates preserved
        assert restored2.move_history[0] == (2, 2, "X")
        assert restored2.move_history[1] == (1, 1, "O")


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_immutability_enforcement(self):
        """Test that GameState is truly immutable."""
        state = GameState()

        with pytest.raises((AttributeError, Exception)):
            state.current_player = "O"

    def test_all_corner_moves_1based(self):
        """Test all four corners using 1-based indexing."""
        corners_1based = [(1, 1), (1, 3), (3, 1), (3, 3)]
        corners_internal = [(0, 0), (0, 2), (2, 0), (2, 2)]

        for (ext_r, ext_c), (int_r, int_c) in zip(corners_1based, corners_internal):
            state = GameState()
            state = state.make_move(ext_r, ext_c)

            # Verify internal representation
            assert state.board_state[int_r][int_c] == "X"

            # Verify move history is 1-based
            assert state.move_history[0] == (ext_r, ext_c, "X")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])