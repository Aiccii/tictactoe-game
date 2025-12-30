# TicTacToe Game Engine with AI and ML Integration

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)

A comprehensive, production-ready TicTacToe implementation featuring an immutable game engine, advanced MCTS-based AI, neural network integration, and a complete REST API with database persistence.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Docker Deployment](#docker-deployment)
- [Architecture](#architecture)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [AI Components](#ai-components)
- [Database Schema](#database-schema)
- [Testing](#testing)
- [Development](#development)


## Overview

This project implements a complete TicTacToe game system with multiple interfaces (CLI, REST API, RabbitMQ messaging) and advanced AI capabilities. The system uses an immutable game state design pattern, ensuring thread-safety and enabling features like move history tracking and game state analysis.

### What is TicTacToe?

TicTacToe (also known as Noughts and Crosses) is a classic two-player game played on a 3×3 grid. Players take turns marking spaces with their symbol (X or O). The first player to get three of their symbols in a row (horizontally, vertically, or diagonally) wins. If all nine spaces are filled without a winner, the game is a draw.

## Features

- **Immutable Game Engine**: Thread-safe, functional game state management with 1-based indexing
- **Advanced AI**:
  - Monte Carlo Tree Search (MCTS) with configurable difficulty levels
  - Five difficulty tiers: Random, Beginner, Intermediate, Advanced, Expert
  - Adaptive difficulty adjustment based on player performance
  - Neural network ML player integration via REST API
- **Multiple Interfaces**:
  - Interactive command-line interface
  - FastAPI REST API with OpenAPI documentation
  - RabbitMQ message queue integration for platform communication
- **Data Persistence**:
  - PostgreSQL database with comprehensive schema
  - Move-by-move game logging with MCTS statistics
  - Player performance tracking and analytics
- **Self-Play System**: Generate training datasets for ML models
- **Comprehensive Testing**: Full test suite with 100% coverage of core components

## Prerequisites

- **Python**: 3.10 or higher
- **PostgreSQL**: 14 or higher
- **RabbitMQ**: 3.9 or higher (optional, for message queue features)
- **pip**: Latest version
- **virtualenv** or **venv** (recommended)

## Installation

### 1. Clone the Repository

```bash
git clone <https://gitlab.com/kdg-ti/inf-curriculum/domain-integration/integration-5/2025-2026/team6/tictactoe.git>
cd tictactoe
```

### 2. Set Up Virtual Environment

```bash
python -m venv venv

# On Linux/macOS:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
# Core package
pip install -e .

# API dependencies
pip install -r requirements-api.txt

# Development dependencies (optional)
pip install -r requirements-dev.txt
```

### 4. Configure Database

Create a PostgreSQL database and update connection settings in `src/api/config.py`:

```bash
# Create database
createdb tictactoe_db

# Run schema
psql -d tictactoe_db -f src/tictactoe/data/schema.sql
```

Alternatively, use Docker (recommended):

```bash
docker-compose up -d postgres
```

### 5. Environment Configuration

Create a `.env` file in the project root:

```env
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=tictactoe_db
DATABASE_USER=your_username
DATABASE_PASSWORD=your_password

RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASSWORD=guest

ML_SERVICE_URL=http://localhost:8000
```

## Quick Start

### Play via Interactive CLI

```bash
python src/examples/interactive_cli.py
```

### Run Simple Game Engine

```bash
python src/tictactoe/engine.py
```

### Start REST API Server

```bash
# From project root with package installed
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# Or using module path
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```

Access the API documentation at `http://localhost:8000/docs`

### Test the API

```bash
python test_api.py
```

### Docker Deployment

Run the entire stack with Docker Compose:

```bash
# Start all services (API + PostgreSQL)
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

The API will be available at `http://localhost:8001` and PostgreSQL at port `5434`.

## Architecture

### Core Components

1. **GameState** (`src/tictactoe/engine.py`)
   - Immutable state container using tuples
   - 1-based indexing (rows and columns: 1-3)
   - Functional move validation and state transitions

2. **AI System** (`src/tictactoe/ai/`)
   - **MCTS Algorithm**: Monte Carlo Tree Search with UCB1 selection
   - **Difficulty Levels**: Configurable iterations, exploration constants, and epsilon values
   - **Dynamic Adjustment**: Adapts difficulty based on player win rate
   - **ML Integration**: Neural network player via external ML service

3. **API Layer** (`src/api/`)
   - FastAPI REST endpoints with Pydantic validation
   - Database service for game persistence
   - RabbitMQ consumer for platform integration
   - Comprehensive error handling

4. **Data Layer** (`src/tictactoe/data/`)
   - PostgreSQL schema with normalized tables
   - Move-by-move logging with MCTS statistics
   - Player tracking and game history

### Design Patterns

- **Immutability**: All game state modifications return new instances
- **Functional Programming**: Pure functions for game logic
- **Repository Pattern**: Database abstraction layer
- **Factory Pattern**: AI player creation
- **Adapter Pattern**: Logging interface for multiple backends

## Usage

### Game Modes

1. **Player vs Player (PvP)**: Two human players
2. **Player vs AI (PvAI)**: Human vs MCTS AI with configurable difficulty
3. **Player vs ML (PvML)**: Human vs neural network ML model

### Creating a Game

**Via API:**

```bash
curl -X POST http://localhost:8000/api/v1/games \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "pvai",
    "player_symbol": "X",
    "ai_difficulty": "intermediate"
  }'
```

**Via CLI:**

Select game mode from the interactive menu.

### Making a Move

Moves use 1-based indexing:

```bash
curl -X POST http://localhost:8000/api/v1/games/{game_id}/moves \
  -H "Content-Type: application/json" \
  -d '{"row": 2, "col": 2}'
```

## API Documentation

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check and system status |
| POST | `/api/v1/games` | Create new game |
| GET | `/api/v1/games` | List all games |
| GET | `/api/v1/games/{id}` | Get game details |
| POST | `/api/v1/games/{id}/moves` | Make a move |
| GET | `/api/v1/games/{id}/board` | Get current board state |
| DELETE | `/api/v1/games/{id}` | Delete game |

Full API documentation available at `/docs` when running the server.

## AI Components

### Monte Carlo Tree Search (MCTS)

The AI uses MCTS algorithm with four phases:

1. **Selection**: Traverse tree using UCB1 formula
2. **Expansion**: Add new child nodes
3. **Simulation**: Random playout to terminal state
4. **Backpropagation**: Update node statistics

### Difficulty Levels

| Level | Iterations | Exploration (C) | Randomness (ε) |
|-------|-----------|-----------------|----------------|
| Random | 1 | N/A | 1.0 |
| Beginner | 50 | 1.0 | 0.3 |
| Intermediate | 500 | 1.414 | 0.1 |
| Advanced | 2000 | 1.414 | 0.05 |
| Expert | 5000 | 1.414 | 0.0 |

### Adaptive Difficulty

The system tracks player performance and adjusts AI difficulty:

- Win rate > 70%: Increase difficulty
- Win rate < 30%: Decrease difficulty
- Adjustments made after minimum 5 games

### ML Player


The ML player sends board states to the service and receives move predictions.

## Database Schema

### Key Tables

- **players**: Player profiles and statistics
- **games**: Game metadata and outcomes
- **moves**: Individual move records with MCTS statistics
- **game_states**: Board state snapshots
- **player_stats**: Performance metrics


## Testing

### Run All Tests

```bash
pytest
```

### Run with Coverage

```bash
pytest --cov=src --cov-report=html
```

### Run Specific Test Suite

```bash
# Core game engine tests
pytest tests/test_game_state.py

# AI tests
pytest tests/test_ai.py

# API tests (requires running server)
pytest tests/test_api.py
```

### Test Self-Play Dataset Generation

```bash
python src/tictactoe/ai/self_play.py
```

## Development

### Code Structure

```
tictactoe/
├── src/
│   ├── tictactoe/          # Core game package
│   │   ├── ai/             # AI components (MCTS, difficulty, ML player)
│   │   ├── data/           # Data persistence & schema
│   │   └── engine.py       # Game engine
│   ├── api/                # FastAPI application
│   │   ├── models/         # Pydantic request/response models
│   │   ├── services/       # Business logic
│   │   ├── routes/         # API endpoints
│   │   └── rabbitmq_consumer.py  # Message queue integration
│   ├── examples/           # Interactive CLI examples
│   └── scripts/            # Data generation & export scripts
├── tests/                  # Test suite
├── Dockerfile              # API container definition
├── docker-compose.yml      # Full stack orchestration
└── requirements*.txt       # Dependencies
```

### Adding New AI Difficulty

1. Define configuration in `src/tictactoe/ai/difficulty.py`
2. Add to `DIFFICULTY_CONFIGS` dictionary
3. Update tests in `tests/test_ai.py`

### Extending the API

1. Add request/response models to `src/api/models/`
2. Implement business logic in `src/api/services/`
3. Create route handlers in `src/api/routes/`
4. Update OpenAPI documentation

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes with tests
4. Run test suite: `pytest`
5. Commit changes: `git commit -am 'Add feature'`
6. Push to branch: `git push origin feature-name`
7. Submit pull request

### Code Style

- Follow PEP 8 guidelines
- Use type hints for all functions
- Write docstrings for public APIs
- Maintain test coverage above 90%
##  License

This project is part of the Bandit gaming platform.

---

##  Developer

Built with Love for the Bandit gaming platform

**Need Help?** Check the `/docs` endpoint for interactive API documentation or open an issue on GitLab.
