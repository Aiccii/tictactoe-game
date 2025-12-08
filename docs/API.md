# TicTacToe REST API Documentation

## Overview

The TicTacToe REST API provides endpoints for:
- Playing games against MCTS-based AI (multiple difficulty levels)
- Playing games against ML-based AI (neural network predictions)
- Player vs Player games
- Managing game state and history

## Base URLs

| Service | URL | Description |
|---------|-----|-------------|
| TicTacToe API | `http://localhost:8001` | Main game API |
| ML Service | `http://localhost:8000` | Neural network predictions |

## Authentication

Currently, no authentication is required. In production, implement JWT or OAuth2.

---

## Health Endpoints

### API Health Check

**Endpoint:** `GET /health`

**Response (200 OK):**

```json
{
  "status": "healthy",
  "database": "healthy",
  "version": "1.0.0"
}
```

### ML Service Health Check

**Endpoint:** `GET /api/v1/ml-games/health`

**Response (200 OK):**

```json
{
  "ml_service_available": true,
  "ml_service_url": "http://localhost:8000"
}
```

---

## MCTS AI Games (`/api/v1/games`)

### Create Game

**Endpoint:** `POST /api/v1/games`

**Description:** Start a new game against MCTS-based AI or another player.

**Request Body:**

```json
{
  "mode": "pvai",
  "player_symbol": "X",
  "ai_difficulty": "intermediate",
  "adaptive_difficulty": false
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `mode` | string | Yes | `"pvai"` (vs AI) or `"pvp"` (vs player) |
| `player_symbol` | string | Yes | `"X"` or `"O"` - your symbol |
| `ai_difficulty` | string | If pvai | `random`, `beginner`, `intermediate`, `advanced`, `expert` |
| `adaptive_difficulty` | boolean | No | Enable adaptive difficulty based on player stats |
| `player1_info` | object | If adaptive | Player statistics for adaptive difficulty |

**Response (201 Created):**

```json
{
  "game_id": "550e8400-e29b-41d4-a716-446655440000",
  "mode": "pvai",
  "player_symbol": "X",
  "ai_symbol": "O",
  "ai_difficulty": "intermediate",
  "board": [[null, null, null], [null, null, null], [null, null, null]],
  "current_player": "X",
  "status": "ongoing",
  "game_over": false,
  "winner": null,
  "winning_line": null,
  "created_at": "2025-12-08T10:30:00Z",
  "ai_first_move": null
}
```

### Get Game State

**Endpoint:** `GET /api/v1/games/{game_id}`

**Response (200 OK):**

```json
{
  "game_id": "550e8400-e29b-41d4-a716-446655440000",
  "mode": "pvai",
  "player_symbol": "X",
  "ai_symbol": "O",
  "ai_difficulty": "intermediate",
  "board": [["X", null, null], [null, "O", null], [null, null, null]],
  "current_player": "X",
  "status": "ongoing",
  "game_over": false,
  "winner": null,
  "winning_line": null,
  "created_at": "2025-12-08T10:30:00Z"
}
```

### List Games

**Endpoint:** `GET /api/v1/games`

**Query Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `game_status` | string | Filter by status: `ongoing`, `x_wins`, `o_wins`, `draw` |

**Response (200 OK):**

```json
{
  "games": [
    {
      "game_id": "550e8400-e29b-41d4-a716-446655440000",
      "mode": "pvai",
      "status": "ongoing",
      "current_player": "X",
      "created_at": "2025-12-08T10:30:00Z"
    }
  ],
  "total": 1
}
```

### Make Move

**Endpoint:** `POST /api/v1/games/{game_id}/moves`

**Description:** Make a move. In pvai mode, AI responds automatically.

**Request Body:**

```json
{
  "row": 2,
  "col": 2
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `row` | integer | Yes | Row (1-3) |
| `col` | integer | Yes | Column (1-3) |

**Response (200 OK):**

```json
{
  "human_move": {
    "row": 2,
    "col": 2,
    "think_time_ms": 5
  },
  "ai_move": {
    "row": 1,
    "col": 1,
    "think_time_ms": 324
  },
  "board": [["O", null, null], [null, "X", null], [null, null, null]],
  "current_player": "X",
  "status": "ongoing",
  "game_over": false,
  "winner": null,
  "winning_line": null
}
```

### Get Board State

**Endpoint:** `GET /api/v1/games/{game_id}/board`

**Response (200 OK):**

```json
{
  "board": [["X", null, null], [null, "O", null], [null, null, null]],
  "current_player": "X",
  "status": "ongoing",
  "legal_moves": [[1, 2], [1, 3], [2, 1], [2, 3], [3, 1], [3, 2], [3, 3]]
}
```

### Delete Game

**Endpoint:** `DELETE /api/v1/games/{game_id}`

**Response:** `204 No Content`

---

## ML AI Games (`/api/v1/ml-games`)

Play against a neural network-based AI that uses trained models for move prediction.

### Create ML Game

**Endpoint:** `POST /api/v1/ml-games`

**Description:** Start a new game against the ML AI.

**Request Body:**

```json
{
  "player_symbol": "X"
}
```

**Response (201 Created):**

```json
{
  "game_id": "660e8400-e29b-41d4-a716-446655440001",
  "player_symbol": "X",
  "ml_symbol": "O",
  "board": [[null, null, null], [null, null, null], [null, null, null]],
  "current_player": "X",
  "status": "ongoing",
  "game_over": false,
  "winner": null,
  "created_at": "2025-12-08T10:30:00Z",
  "ml_first_move": null
}
```

### Get ML Game State

**Endpoint:** `GET /api/v1/ml-games/{game_id}`

**Response (200 OK):**

```json
{
  "game_id": "660e8400-e29b-41d4-a716-446655440001",
  "player_symbol": "X",
  "ml_symbol": "O",
  "board": [["X", null, null], [null, "O", null], [null, null, null]],
  "current_player": "X",
  "status": "ongoing",
  "game_over": false,
  "winner": null,
  "created_at": "2025-12-08T10:30:00Z"
}
```

### List ML Games

**Endpoint:** `GET /api/v1/ml-games`

**Response (200 OK):**

```json
{
  "games": [
    {
      "game_id": "660e8400-e29b-41d4-a716-446655440001",
      "player_symbol": "X",
      "ml_symbol": "O",
      "status": "ongoing",
      "current_player": "X",
      "created_at": "2025-12-08T10:30:00Z"
    }
  ],
  "total": 1
}
```

### Make Move in ML Game

**Endpoint:** `POST /api/v1/ml-games/{game_id}/moves`

**Description:** Make a move. ML AI responds automatically.

**Request Body:**

```json
{
  "row": 1,
  "col": 1
}
```

**Response (200 OK):**

```json
{
  "human_move": {
    "row": 1,
    "col": 1,
    "think_time_ms": 2
  },
  "ml_move": {
    "row": 2,
    "col": 2,
    "think_time_ms": 45
  },
  "board": [["X", null, null], [null, "O", null], [null, null, null]],
  "current_player": "X",
  "status": "ongoing",
  "game_over": false,
  "winner": null
}
```

### Delete ML Game

**Endpoint:** `DELETE /api/v1/ml-games/{game_id}`

**Response:** `204 No Content`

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

## AI Difficulty Levels (MCTS)

| Level | Iterations | Epsilon | Description |
|-------|-----------|---------|-------------|
| `random` | 1 | 1.0 | Completely random moves |
| `beginner` | 100 | 0.3 | Weak AI, makes many mistakes |
| `intermediate` | 500 | 0.1 | Balanced play, occasional mistakes |
| `advanced` | 2000 | 0.02 | Strong play, rare mistakes |
| `expert` | 5000 | 0.0 | Perfect play, optimal moves |

## ML AI

The ML AI uses trained RandomForest models:
- **Policy Model**: Predicts best move (~69% accuracy)
- **Value Model**: Evaluates board positions (R² = 0.73)

---

## Error Handling

All errors follow a standard format:

```json
{
  "error": "error_code",
  "message": "Human-readable error message",
  "details": {}
}
```

### Common HTTP Status Codes

| Status | Meaning |
|--------|---------|
| 200 | Success |
| 201 | Created |
| 204 | No Content (successful delete) |
| 400 | Bad Request (invalid move, game rules violation) |
| 404 | Not Found (game not found) |
| 503 | Service Unavailable (ML service not available) |

### Error Examples

**Invalid Move:**
```json
{
  "error": "invalid_move",
  "message": "Square (2, 2) is not a valid move",
  "legal_moves": [[1, 1], [1, 2], [1, 3]]
}
```

**Game Not Found:**
```json
{
  "error": "game_not_found",
  "message": "Game 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

**ML Service Unavailable:**
```json
{
  "error": "ml_service_unavailable",
  "message": "ML service at http://localhost:8000 is not available",
  "hint": "Make sure the ML API is running"
}
```

---

## Running the API

### Using Docker Compose:

```bash
# Start all services (DB + API on port 8001)
docker-compose up -d

# ML service should already be running on port 8000
```

### Manual Start:

```bash
# Start TicTacToe API
uvicorn src.api.main:app --port 8001 --reload

# ML API should be running separately on port 8000
```

### Access Documentation:

- Swagger UI: `http://localhost:8001/docs`
- ReDoc: `http://localhost:8001/redoc`

---

## Testing

### Using HTTP file (VS Code REST Client):

```bash
tests/api_tests.http
```

### Using curl:

```bash
# Create MCTS game
curl -X POST http://localhost:8001/api/v1/games \
  -H "Content-Type: application/json" \
  -d '{"mode": "pvai", "player_symbol": "X", "ai_difficulty": "intermediate"}'

# Create ML game
curl -X POST http://localhost:8001/api/v1/ml-games \
  -H "Content-Type: application/json" \
  -d '{"player_symbol": "X"}'
```

---

## Architecture

```
┌─────────────────┐     ┌─────────────────┐
│   Frontend      │────▶│  TicTacToe API  │
│   (Port 3000)   │     │   (Port 8001)   │
└─────────────────┘     └────────┬────────┘
                                 │
                    ┌────────────┼────────────┐
                    ▼            ▼            ▼
              ┌──────────┐ ┌──────────┐ ┌──────────┐
              │ PostgreSQL│ │ MCTS AI  │ │  ML API  │
              │ (Port 5432)│ │ (internal)│ │(Port 8000)│
              └──────────┘ └──────────┘ └──────────┘
```
