# Tic-Tac-Toe Engine: Prompt Engineering Log

- **Project:** Python Tic-Tac-Toe Refactoring (Java Legacy to Modern Python)
- **Date:** NOvemeber, December 2025
- **Methodology:** Iterative refinement using Senior Architect persona and Meta-Prompting.

---

## Phase 1: Architecture & Analysis

### Prompt 1: Legacy Code Audit
**Goal:** Analyze technical debt in the legacy Java code before writing a single line of Python. Establishing architectural constraints.

**Prompt:**
> Act as a Senior Software Architect. I have a legacy Tic-Tac-Toe engine written in Java (code attached below). It relies heavily on static methods and console I/O, which makes it hard to test or integrate into a GUI.
>
> Analyze the code and outline a plan to refactor this into idiomatic Python 3.11+. Specifically:
> 1. Identify "Anti-Patterns" in the current Java code regarding state management.
> 2. Suggest a Python architecture that strictly decouples logic from user input.
> 3. Compare using a standard `class` vs. a `dataclass` for the GameState.
> 4. How can we ensure the game state is immutable to support future features like "Undo"?

---

### Prompt 2: Interface Definition (The Contract)
**Goal:** Define the API boundaries and type hints before implementation to ensure type safety.

**Prompt:**
> Based on your analysis, I want to proceed with the **Immutable Dataclass** pattern. Before we write the full implementation, please draft a **Python Protocol (Interface)** or the function signatures for this engine.
>
> I want to clearly see:
> - The inputs and outputs for `make_move`.
> - How we will represent the board (List of Lists vs Flat Tuple).
> - The specific Type Hints (e.g., `Literal["X", "O"]`, `Optional[str]`) we should use to prevent invalid states.
> - Do not write the full logic yet, just the "skeleton" and type definitions.

---

## Phase 2: Core Implementation

### Prompt 3: The Conversion
**Goal:** Execute the refactoring based on the defined spec.
*(Note: This includes the full legacy Java code for context)*

**Prompt:**
Convert Java TicTacToe Engine to Python

Context:
- Target Python version: 3.11+
- Target API: a `GameState` dataclass with:
  - `board_state: List[List[str]]` (3x3 board, " ", "X", "O")
  - `current_player: Literal["X","O"]` (starts with "X")
  - `turn_number: int`
  - `move_history: List[Tuple[int,int,str]]`
  - `game_status: Literal["ongoing","win","draw"]`
  - `winner: Optional[str]`
- Methods:
  - `legal_moves() -> List[Tuple[int,int]]`
  - `make_move(row:int, col:int) -> GameState`
  - internal win checking (rows/cols/diagonals)
  - `serialize() -> str` and `@classmethod deserialize(str) -> GameState`
- Provide `pytest` tests for wins, draws, invalid moves, and serialize/deserialize

Instructions:
1) First provide a direct functional translation of the Java engine code (no UI).
2) Then provide a refactor to idiomatic Python using `@dataclass`, type hints, and clear exceptions.
3) Provide `pytest` tests in a separate code block.
4) List assumptions (indexing, tokens, data structures) at the top.
5) Exclude any GUI/console I/O; focus only on engine logic.

Legacy Java source (engine-only) below:
```java

import java.util.Scanner;

public class TicTacToe {

    // The grid where the game is played, represented as a 2D array
    private static char[][] grid = new char[3][3];

    // The players, represented as X and O
    private static final char PLAYER_X = 'X';
    private static final char PLAYER_O = 'O';

    // The current player
    private static char currentPlayer = PLAYER_X;

    public static void main(String[] args) {
        // Initialize the grid with empty spaces
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j < 3; j++) {
                grid[i][j] = ' ';
            }
        }

        // Start the game loop
        while (true) {
            // Print the grid
            printGrid();

            // Prompt the current player to make a move
            System.out.println("Player " + currentPlayer + ", enter your move (row, col): ");
            Scanner scanner = new Scanner(System.in);
            int row = scanner.nextInt();
            int col = scanner.nextInt();

            // Update the grid with the player's move
            grid[row][col] = currentPlayer;

            // Check if the game is over
            if (isGameOver()) {
                // Print the final grid
                printGrid();

                // Print the winner (if any)
                if (hasWinner()) {
                    System.out.println("Player " + currentPlayer + " wins!");
                } else {
                    System.out.println("It's a tie!");
                }

                // End the game loop
                break;
            }

            // Switch to the other player
            currentPlayer = (currentPlayer == PLAYER_X) ? PLAYER_O : PLAYER_X;
        }
    }

    // Print the grid to the console
    private static void printGrid() {
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j < 3; j++) {
                System.out.print(grid[i][j]);
                if (j < 2) {
                    System.out.print("|");
                }
            }
            System.out.println();
            if (i < 2) {
                System.out.println("-+-+-");
            }
        }
    }

    // Check if the game is over (i.e. someone has won or there are no more empty spaces)
    private static boolean isGameOver() {
        return hasWinner() || isFull();
    }

    // Check if there is a winner (i.e. someone has three marks in a row)
    private static boolean hasWinner() {
        // Check for horizontal wins
        for (int i = 0; i < 3; i++) {
            if (isRowWin(i)) {
                return true;
            }
        }

        // Check for vertical wins
        for (int i = 0; i < 3; i++) {
            if (isColWin(i)) {
                return true;
            }
        }

        // Check for diagonal wins
        if (isDiag1Win() || isDiag2Win()) {
            return true;
        }

        // If none of the above checks passed, there is no winner
        return false;
    }

    // Check if the given row has a winning combination
    private static boolean isRowWin(int row) {
        return (grid[row][0] != ' ' && grid[row][0] == grid[row][1] && grid[row][1] == grid[row][2]);
    }

    // Check if the given column has a winning combination
    private static boolean isColWin(int col) {
        return (grid[0][col] != ' ' && grid[0][col] == grid[1][col] && grid[1][col] == grid[2][col]);
    }

    // Check if the first diagonal has a winning combination
    private static boolean isDiag1Win() {
        return (grid[0][0] != ' ' && grid[0][0] == grid[1][1] && grid[1][1] == grid[2][2]);
    }

    // Check if the second diagonal has a winning combination
    private static boolean isDiag2Win() {
        return (grid[0][2] != ' ' && grid[0][2] == grid[1][1] && grid[1][1] == grid[2][0]);
    }

    // Check if there are no more empty spaces in the grid
    private static boolean isFull() {
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j < 3; j++) {
                if (grid[i][j] == ' ') {
                    return false;
                }
            }
        }
        return true;
    }
} 
```

---

## Phase 3: QA & Friction Analysis

### Prompt 4: Quality Assurance & Edge Cases
**Goal:** Verify the robustness of the new Python code before moving to UI integration.

**Prompt:**
> I've reviewed the generated Python code. It looks functional, but I need to ensure it's robust.
>
> **Act as a QA Engineer.** Review the `check_winner` logic in the code above. Are there any edge cases we missed?
> 1. Specifically, verify if the code correctly handles a "Win on the very last move". Does it prioritize the Win status over the Draw status?
> 2. Generate a specific `pytest` case for this scenario: A board is full (9 moves), but the last move created a winning line. The status must be `win`, not `draw`.
> 3. Does the JSON serialization handle the `Optional` winner field correctly when it is None?

### Prompt 5: UX Analysis (The Pivot)
**Goal:** Discuss the index-friction problem. This prompts the decision to refactor to 1-based indexing in Phase 4.

**Prompt:**
> I am building a text-based frontend for this engine, and I'm realizing that 0-based indexing (0,0 to 2,2) is confusing for non-technical users and testers.
>
> Discuss the trade-offs of switching the **Public API** to 1-based indexing (1,1 to 3,3) while keeping the internal logic 0-based to avoid rewriting the win-check algorithms.
> - What are the risks regarding "off-by-one" errors?
> - How should we handle the mapping at the API boundary (Input/Output validation) to ensure the internal logic remains untouched?
> - Suggest a mapping strategy for the `move_history`.

---

## Phase 4: Refinement & Polishing

### Prompt 6: The API Refactor (1-based Indexing)
**Goal:** Apply the UX decision from Prompt 5 using strict constraints.

**Prompt:**
# Task: Switch TicTacToe Python engine from 0-based to 1-based indexing (public API, UX, and data)
---
Objective
Convert all public-facing behavior from 0-based (0..2) to 1-based (1..3) indexing while preserving your current architecture (immutable GameState, dataclass, JSON serialization, validations, and tests). Internal representation may remain 0-based; apply mapping at the API boundary.

Must-keep assumptions (do not change)
- Immutability: GameState remains immutable; make_move returns a NEW instance
- Tokens: "X" and "O"; " " for empty cells
- Player Order: "X" starts first
- Validation: invalid operations raise ValueError with clear messages
- Serialization: JSON
- Move History: list/tuple of (row, col, player) — now stored in 1-based coordinates

Required changes (do all of these)
1) Public API to 1-based
   - All methods that accept/return board positions must use 1..3:
     - make_move(row:int, col:int) accepts 1..3
     - legal_moves() returns positions as (row, col) in 1..3
   - Any CLI/print helpers and docstrings must show rows/cols labeled 1..3.

2) Boundary mapping
   - You MAY keep the internal board as 0-based (0..2) but must:
     - Convert external 1..3 → internal 0..2 on input
     - Convert internal 0..2 → external 1..3 on output
   - Do NOT modify win/draw logic except for these mappings.

3) Move history and serialization
   - Store move_history entries as 1-based (row, col, player).
   - Update serialize/deserialize so persisted and restored move_history remains 1-based.
   - Document this in docstrings.

4) Input validation and error messages
   - make_move must reject any row/col outside 1..3 with ValueError and a message mentioning "1..3".
   - Attempting to move on an occupied cell or after game over still raises ValueError (messages unchanged except for index range references).

5) Tests (pytest)
   - Update/add tests to enforce 1-based API:
     - Initial: len(legal_moves()) == 9 and all moves are in {(1..3),(1..3)}.
     - make_move(1,1) places top-left; make_move(3,3) places bottom-right.
     - Out of range examples (0,1), (4,1) raise ValueError mentioning "1..3".
     - Win example in 1-based space (X wins top row):
       (1,1) X, (2,1) O, (1,2) X, (2,2) O, (1,3) X → status "win", winner "X".
     - Draw detection using only 1-based moves.
     - move_history entries are stored as 1-based tuples.
     - serialize/deserialize roundtrip preserves 1-based move_history and full state.
   - Keep immutability tests (make_move returns a new instance; frozen dataclass/no in-place mutation).

Return format (very important)
- Return FULL updated file contents (not snippets) for:
  - tictactoe_engine.py (immutable engine)
  - test_tictactoe_engine.py (pytest suite)
  - If you touched any helper/CLI module, include it too.
- Use separate code blocks for each file, with exact filenames in headers.

Assumptions and mapping to document in code
- External/public indexing: 1..3 (rows and columns)
- Internal indexing (if retained): 0..2
- Mapping: external r,c → internal r-1,c-1 on input; internal i,j → external i+1,j+1 on output
- move_history is persisted as 1-based

---

## Phase 5: Documentation & Retrospective

### Prompt 7: Final Documentation & Reflection
**Goal:** Generate the final deliverables and reflect on the lessons learned (addressing course feedback).

**Prompt:**
> We have completed the refactoring. The engine is now 1-based, immutable, and fully tested.
>
> To finalize the project, help me generate a **"Reflections & Lessons Learned"** summary for my course submission. Focus on:
> 1. The value of **Immutability** for debugging (state snapshots).
> 2. The complexity added by the **Boundary Mapping** (0-based vs 1-based) and why it was worth it for UX.
> 3. How **Meta-Prompting** (analyzing before coding) saved time on debugging.
>
> Also, provide a short `README.md` snippet showing how to install `pytest` and run the specific test suite.

---

## Final Project Reflections (Generated Outcome)

**Lessons Learned:**
* **Separation of Concerns:** By using Prompt 1 to analyze the architecture first, we successfully decoupled the UI (which required 1-based indexing) from the Core Logic (which used 0-based arrays). This made the Refactor in Prompt 6 much safer.
* **Immutability:** Moving from Java's `static grid` to Python's frozen `GameState` dataclass allows us to easily implement "Undo" or "Replay" features in the future, as we simply reload a previous state object rather than reversing array mutations.
* **Iterative Prompting:** The initial prompts focused on *correctness*, while later prompts (Prompt 5 & 6) focused on *usability*. This separation prevented us from trying to do too much in a single prompt.