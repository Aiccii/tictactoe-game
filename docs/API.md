# TicTacToe REST API Documentation

## Overview

The TicTacToe REST API provides endpoints for:
- Starting new games (player vs AI or player vs player)
- Making moves (both player and AI moves)
- Managing game state
- Recording game outcomes

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

Currently, no authentication is required. In production, implement JWT or OAuth2.

---

## Endpoints

### 1. Game Start

**Endpoint:** `POST /game_start`

**Description:** Initialize a new game with specified configuration.

**Request Body:**

```json
{
  "game_mode": "player_vs_ai",
  "ai_type": "prefixed",
  "ai_difficulty": "intermediate",
  "player_x": {
    "player_id": "player_123",
    "username": "john_doe",
    "skill_level": "beginner"
  },
  "player_o": null
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `game_mode` | string | Yes | Either `"player_vs_ai"` or `"player_vs_player"` |
| `ai_type` | string | If `player_vs_ai` | `"adaptive"` (learns from player) or `"prefixed"` (fixed difficulty) |
| `ai_difficulty` | string | If `prefixed` | One of: `random`, `beginner`, `intermediate`, `advanced`, `expert` |
| `player_x` | PlayerInfo | Yes | Information about player X (always the human in player_vs_ai) |
| `player_o` | PlayerInfo | If `player_vs_player` | Information about player O |

**PlayerInfo Structure:**

```json
{
  "player_id": "unique_player_id",
  "username": "player_name",
  "skill_level": "beginner"  // Optional
}
```

**Response (201 Created):**

```json
{
  "game_id": "game_abc123def456",
  "game_mode": "player_vs_ai",
  "ai_type": "prefixed",
  "ai_difficulty": "intermediate",
  "board": [
    [" ", " ", " "],
    [" ", " ", " "],
    [" ", " ", " "]
  ],
  "current_player": "X",
  "legal_moves": [[1, 1], [1, 2], [1, 3], [2, 1], [2, 2], [2, 3], [3, 1], [3, 2], [3, 3]],
  "game_status": "ongoing",
  "turn_number": 0,
  "created_at": "2025-12-01T10:30:00"
}
```

**Example:**

```bash
curl -X POST http://localhost:8000/api/v1/game_start \
  -H "Content-Type: application/json" \
  -d '{
    "game_mode": "player_vs_ai",
    "ai_type": "prefixed",
    "ai_difficulty": "intermediate",
    "player_x": {
      "player_id": "player_123",
      "username": "john_doe",
      "skill_level": "beginner"
    }
  }'
```

---

### 2. Player Move

**Endpoint:** `POST /move/player`

**Description:** Submit a move from the player.

**Request Body:**

```json
{
  "game_id": "game_abc123def456",
  "player_id": "player_123",
  "row": 2,
  "col": 2
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `game_id` | string | Yes | Game identifier from game_start |
| `player_id` | string | Yes | ID of the player making the move |
| `row` | integer | Yes | Row coordinate (1-based: 1..3) |
| `col` | integer | Yes | Column coordinate (1-based: 1..3) |

**Response (200 OK):**

```json
{
  "game_id": "game_abc123def456",
  "player_id": "player_123",
  "row": 2,
  "col": 2,
  "board": [
    [" ", " ", " "],
    [" ", "X", " "],
    [" ", " ", " "]
  ],
  "current_player": "O",
  "legal_moves": [[1, 1], [1, 2], [1, 3], [2, 1], [2, 3], [3, 1], [3, 2], [3, 3]],
  "game_status": "ongoing",
  "turn_number": 1,
  "next_action": "get_ai_move"
}
```

**Fields in Response:**

| Field | Description |
|-------|-------------|
| `next_action` | What should happen next: `await_player_move`, `get_ai_move`, or `game_over` |
| `game_status` | Current status: `ongoing`, `win`, or `draw` |

**Errors:**

- `400 Bad Request`: Invalid move (occupied cell, wrong player, game not ongoing)
- `404 Not Found`: Game not found
- `422 Unprocessable Entity`: Invalid request body (out of bounds coordinates)

**Example:**

```bash
curl -X POST http://localhost:8000/api/v1/move/player \
  -H "Content-Type: application/json" \
  -d '{
    "game_id": "game_abc123def456",
    "player_id": "player_123",
    "row": 2,
    "col": 2
  }'
```

---

### 3. AI Move

**Endpoint:** `POST /move/ai`

**Description:** Get the AI's next move.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `game_id` | string | Yes | Game identifier |

**Request Body:** Empty (no body required)

**Response (200 OK):**

```json
{
  "game_id": "game_abc123def456",
  "ai_player": "O",
  "row": 1,
  "col": 1,
  "board": [
    ["O", " ", " "],
    [" ", "X", " "],
    [" ", " ", " "]
  ],
  "current_player": "X",
  "legal_moves": [[1, 2], [1, 3], [2, 1], [2, 3], [3, 1], [3, 2], [3, 3]],
  "game_status": "ongoing",
  "turn_number": 2,
  "move_stats": {
    "move": [1, 1],
    "mcts_used": true,
    "random": false,
    "visit_counts": {"(1, 1)": 523, "(1, 2)": 445, ...},
    "evaluations": {"(1, 1)": 0.65, "(1, 2)": 0.42, ...},
    "total_simulations": 500,
    "exploration_constant": 1.414
  }
}
```

**Fields:**

| Field | Description |
|-------|-------------|
| `move_stats` | Statistics about AI's decision-making (optional, useful for logging/analysis) |

**Errors:**

- `400 Bad Request`: Not a player_vs_ai game or not AI's turn
- `404 Not Found`: Game not found

**Example:**

```bash
curl -X POST "http://localhost:8000/api/v1/move/ai?game_id=game_abc123def456"
```

---

### 4. Game Over

**Endpoint:** `POST /game_over`

**Description:** Record the end of a game.

**Request Body:**

```json
{
  "game_id": "game_abc123def456",
  "winner": "X",
  "game_status": "win",
  "move_history": [
    [1, 1, "X"],
    [2, 1, "O"],
    [2, 2, "X"],
    [3, 1, "O"],
    [3, 3, "X"]
  ],
  "final_board": [
    ["X", " ", " "],
    ["O", "X", " "],
    ["O", " ", "X"]
  ],
  "total_turns": 5
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `game_id` | string | Yes | Game identifier |
| `winner` | string or null | Yes | Winner token: `"X"`, `"O"`, or `null` for draw |
| `game_status` | string | Yes | `"win"` or `"draw"` |
| `move_history` | array | Yes | List of moves: `[row, col, player]` with 1-based coords |
| `final_board` | array | Yes | 3x3 final board state |
| `total_turns` | integer | Yes | Total moves made |

**Response (200 OK):**

```json
{
  "game_id": "game_abc123def456",
  "winner": "X",
  "result": "win",
  "summary": "Player X won the game",
  "recorded_at": "2025-12-01T10:35:00"
}
```

**Errors:**

- `400 Bad Request`: Game still ongoing
- `404 Not Found`: Game not found

**Example:**

```bash
curl -X POST http://localhost:8000/api/v1/game_over \
  -H "Content-Type: application/json" \
  -d '{
    "game_id": "game_abc123def456",
    "winner": "X",
    "game_status": "win",
    "move_history": [[1, 1, "X"], [2, 1, "O"], [2, 2, "X"], [3, 1, "O"], [3, 3, "X"]],
    "final_board": [["X", " ", " "], ["O", "X", " "], ["O", " ", "X"]],
    "total_turns": 5
  }'
```

---

### 5. Get Game State

**Endpoint:** `GET /game/{game_id}`

**Description:** Retrieve current state of a game.

**Response (200 OK):**

```json
{
  "game_id": "game_abc123def456",
  "board": [
    [" ", " ", " "],
    [" ", "X", " "],
    [" ", " ", " "]
  ],
  "current_player": "O",
  "game_status": "ongoing",
  "turn_number": 1,
  "winner": null,
  "legal_moves": [[1, 1], [1, 2], [1, 3], [2, 1], [2, 3], [3, 1], [3, 2], [3, 3]],
  "move_history": [[2, 2, "X"]]
}
```

**Errors:**

- `404 Not Found`: Game not found

**Example:**

```bash
curl http://localhost:8000/api/v1/game/game_abc123def456
```

---

### 6. Health Check

**Endpoint:** `GET /health`

**Response (200 OK):**

```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

---

## Coordinate System

All coordinates use **1-based indexing**:
- Rows: 1, 2, 3 (top to bottom)
- Columns: 1, 2, 3 (left to right)

```
  1 2 3
1 . . .
2 . . .
3 . . .
```

---

## Game Flow

### Player vs AI

```
1. POST /game_start (player_vs_ai, prefixed/adaptive)
2. Display initial board
3. Player makes move: POST /move/player
4. If game_status != "ongoing", go to step 6
5. If next_action == "get_ai_move":
   a. POST /move/ai
   b. Display new board
   c. Go to step 4
6. POST /game_over (record result)
7. End game
```

### Player vs Player

```
1. POST /game_start (player_vs_player)
2. Display initial board
3. Player X makes move: POST /move/player
4. If game_status != "ongoing", go to step 6
5. Player O makes move: POST /move/player, go to step 4
6. POST /game_over (record result)
7. End game
```

---

## Difficulty Levels (Player vs AI)

### Adaptive Mode
The AI automatically adjusts difficulty based on player performance:
- If player wins >70%: increase difficulty
- If player wins <30%: decrease difficulty
- Otherwise: maintain current difficulty

### Prefixed Difficulties

| Level | Iterations | Epsilon | Description |
|-------|-----------|---------|-------------|
| `random` | 1 | 1.0 | Completely random moves |
| `beginner` | 100 | 0.3 | Weak AI, makes many mistakes |
| `intermediate` | 500 | 0.1 | Balanced play, occasional mistakes |
| `advanced` | 2000 | 0.02 | Strong play, rare mistakes |
| `expert` | 5000 | 0.0 | Perfect play, optimal moves |

---

## Error Handling

All errors follow a standard format:

```json
{
  "error": "Error message",
  "detail": "Additional details (if available)",
  "status_code": 400
}
```

### Common HTTP Status Codes

| Status | Meaning |
|--------|---------|
| 200 | Success (GET, POST for operations) |
| 201 | Created (POST for resource creation) |
| 400 | Bad Request (invalid data, game rules violation) |
| 404 | Not Found (game not found) |
| 422 | Unprocessable Entity (validation error) |
| 500 | Internal Server Error |

---

## Running the API

### Start the server:

```bash
python -m uvicorn src.tictactoe.presentation.api.app:app --reload
```

### Access documentation:

- Swagger UI: `http://localhost:8000/api/docs`
- ReDoc: `http://localhost:8000/api/redoc`
- OpenAPI JSON: `http://localhost:8000/api/openapi.json`

---

## Testing

Run the test suite:

```bash
PYTHONPATH=./src python -m pytest tests/presentation/test_api.py -v
```

Tests cover:
- Game creation (player vs AI, player vs player)
- Valid and invalid moves
- Game state transitions
- AI move generation
- Game completion
- Error handling

---

## Future Enhancements

- [ ] Database persistence for games and player stats
- [ ] User authentication and authorization
- [ ] WebSocket support for real-time game updates
- [ ] Game statistics and leaderboards
- [ ] Replay functionality
- [ ] Move validation with difficulty analysis
- [ ] Rate limiting
- [ ] Caching for frequently accessed game states
