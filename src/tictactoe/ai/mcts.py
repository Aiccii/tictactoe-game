"""
Monte Carlo Tree Search (MCTS) implementation for TicTacToe.

This module provides a complete MCTS algorithm with:
- Selection (UCB1/UCT)
- Expansion
- Rollout (simulation)
- Backpropagation

HOW MCTS WORKS:
---------------
Monte Carlo Tree Search is a search algorithm that builds a tree of possible game states
and uses random simulations (playouts) to evaluate moves.

The algorithm has 4 phases that repeat for N iterations:

1. SELECTION:
   - Start at root (current game state)
   - Traverse down the tree using UCT formula
   - UCT = (Wins/Visits) + C * sqrt(ln(ParentVisits) / Visits)
   - This balances exploitation (good moves) vs exploration (untried moves)
   - Stop when we find a node that hasn't been fully explored

2. EXPANSION:
   - Pick an untried move from the selected node
   - Create a new child node for that move
   - Add it to the tree

3. SIMULATION (Rollout):
   - From the new node, play random moves until the game ends
   - This gives us a result: win (1.0), loss (0.0), or draw (0.5)

4. BACKPROPAGATION:
   - Take the simulation result and update statistics
   - Go back up the tree to the root
   - Update visit count and win count for each node
   - Flip the result at each level (one player's win is opponent's loss)

After all iterations complete:
- Choose the move with the MOST VISITS (most explored = most reliable)
- Return that move

EXAMPLE:
--------
Starting position (X to move):
  1 2 3
1  | |     9 legal moves
  -+-+-
2  | |
  -+-+-
3  | |

After 1000 MCTS iterations, we might have:
- (2,2) center: 400 visits, 250 wins → win rate 62.5%
- (1,1) corner: 300 visits, 180 wins → win rate 60.0%
- (1,2) edge:   200 visits, 100 wins → win rate 50.0%
- (other moves less visited)

Best move = (2,2) because it has most visits (most reliable)

DIFFICULTY LEVELS:
------------------
We control AI strength by changing:
- iterations: More iterations = deeper search = stronger play
  * 100 iterations   → beginner
  * 500 iterations   → intermediate
  * 5000 iterations  → expert
- epsilon: Probability of random move (for mistakes)
  * 0.0  → no mistakes (expert)
  * 0.3  → 30% random moves (beginner)
"""

# Import required modules for MCTS algorithm
import math
import random
from typing import Optional, Dict, Tuple, List
from dataclasses import dataclass, field


# Configuration class - stores parameters for MCTS algorithm
@dataclass
class MCTSConfig:
    """
    Configuration for MCTS algorithm.

    Attributes:
        iterations: Number of search iterations (more = stronger but slower)
        exploration_c: Exploration constant for UCT (sqrt(2) is standard)
        rollout_depth: Maximum depth for random simulation (100 = unlimited for TicTacToe)
        epsilon: Probability of random move instead of best (for difficulty tuning)
    """
    iterations: int = 1000
    exploration_c: float = 1.414  # sqrt(2) is standard for UCB1
    rollout_depth: int = 100  # max depth for rollout (100 = unlimited for TicTacToe)
    epsilon: float = 0.0  # probability of random move (for difficulty tuning)


class MCTSNode:
    """
    Node in the MCTS search tree.

    Each node represents a game state and stores statistics about simulations
    that passed through this state.

    Attributes:
        state: GameState at this node
        parent: Parent node (None for root)
        move: Move that led to this state (1-based coordinates)
        children: Dict mapping moves to child nodes
        visits: Number of times this node was visited during simulations
        wins: Number of wins from this node (from perspective of player who made the move)
        player: Player who made the move to reach this state
        untried_moves: Legal moves not yet expanded (not yet in the tree)

    EXAMPLE:
    --------
    Root node (empty board):
      visits: 1000
      untried_moves: []  (all moves tried)
      children: {(2,2): node_A, (1,1): node_B, ...}

    Child node_A (X played center):
      visits: 400
      wins: 250
      move: (2,2)
      player: "X"
      children: {(1,1): node_C, ...}
    """

    def __init__(self, state, parent=None, move=None, player=None):
        """
        Initialize MCTS node.

        Args:
            state: GameState object
            parent: Parent MCTSNode (None for root)
            move: (row, col) tuple that led to this state (1-based)
            player: Player token who made the move ("X" or "O")
        """
        # --- COMMENTED OUT FOR READING ---
        # Store the game state at this node
        self.state = state
        self.parent = parent
        self.move = move
        self.player = player  # Player who made the move to get here

        # Initialize statistics
        self.children: Dict[Tuple[int, int], 'MCTSNode'] = {}  # Maps move → child node
        self.visits = 0    # Number of times visited in simulations
        self.wins = 0.0    # Number of wins from this position

        # Get all legal moves that haven't been tried yet
        self.untried_moves = list(state.legal_moves())

    def is_fully_expanded(self) -> bool:
        """
        Check if all legal moves have been tried.

        Returns True when all moves have been expanded into child nodes.
        """
        # --- COMMENTED OUT FOR READING ---
        return len(self.untried_moves) == 0

    def is_terminal(self) -> bool:
        """
        Check if this is a terminal game state (game over).

        Returns True if the game has ended (win or draw).
        """
        # --- COMMENTED OUT FOR READING ---
        return self.state.game_status != "ongoing"

    def uct_value(self, exploration_c: float) -> float:
        """
        Calculate UCT (Upper Confidence Bound for Trees) value.

        This formula balances:
        - EXPLOITATION: Choose moves that won often (wins/visits)
        - EXPLORATION: Try moves that haven't been tried much (exploration term)

        Formula: Q/N + C * sqrt(ln(parent_N) / N)
        where:
          Q = wins from this node
          N = visits to this node
          parent_N = visits to parent node
          C = exploration constant (usually sqrt(2))

        Args:
            exploration_c: Exploration constant (typically sqrt(2) = 1.414)

        Returns:
            UCT value (higher = more promising to explore)

        EXAMPLE:
        --------
        Node with high win rate but few visits:
          wins=90, visits=100, parent_visits=1000
          exploitation = 90/100 = 0.90
          exploration = 1.414 * sqrt(ln(1000)/100) = 0.40
          UCT = 0.90 + 0.40 = 1.30 (high - worth exploring!)

        Node with low win rate but many visits:
          wins=300, visits=700, parent_visits=1000
          exploitation = 300/700 = 0.43
          exploration = 1.414 * sqrt(ln(1000)/700) = 0.20
          UCT = 0.43 + 0.20 = 0.63 (lower - already explored enough)
        """
        # --- COMMENTED OUT FOR READING ---
        # If never visited, return infinity (must try at least once)
        if self.visits == 0:
            return float('inf')

        # Calculate exploitation term (win rate)
        exploitation = self.wins / self.visits

        # Calculate exploration term (favor less-visited nodes)
        exploration = exploration_c * math.sqrt(math.log(self.parent.visits) / self.visits)

        return exploitation + exploration

    def best_child(self, exploration_c: float) -> 'MCTSNode':
        """
        Select child with highest UCT value.

        This is used in the SELECTION phase to traverse down the tree.

        Args:
            exploration_c: Exploration constant

        Returns:
            Child node with highest UCT value
        """
        # --- COMMENTED OUT FOR READING ---
        # Find the child with max UCT value
        return max(self.children.values(), key=lambda child: child.uct_value(exploration_c))

    def expand(self) -> 'MCTSNode':
        """
        Expand tree by creating a new child node.

        This is the EXPANSION phase:
        1. Pick an untried move (random choice)
        2. Create new game state by making that move
        3. Create new child node for that state
        4. Add child to this node's children
        5. Remove move from untried_moves list

        Returns:
            Newly created child node
        """
        # --- COMMENTED OUT FOR READING ---
        # Pick a random untried move
        move = random.choice(self.untried_moves)
        self.untried_moves.remove(move)

        # Create new state by making the move
        next_state = self.state.make_move(move[0], move[1])

        # Create child node
        # The player who made this move is the CURRENT player at parent state
        child = MCTSNode(
            state=next_state,
            parent=self,
            move=move,
            player=self.state.current_player
        )

        # Add to children dict
        self.children[move] = child

        return child

    def update(self, result: float):
        """
        Update node statistics after simulation.

        This is part of BACKPROPAGATION phase:
        - Increment visit count
        - Add result to win count

        Args:
            result: Simulation result (1.0 for win, 0.0 for loss, 0.5 for draw)
        """
        # --- COMMENTED OUT FOR READING ---
        self.visits += 1
        self.wins += result


class MCTS:
    """
    Monte Carlo Tree Search implementation.

    This class implements the four phases of MCTS:
    1. Selection - traverse tree using UCT
    2. Expansion - add new node
    3. Simulation - random playout
    4. Backpropagation - update statistics
    """

    def __init__(self, config: MCTSConfig):
        """
        Initialize MCTS with configuration.

        Args:
            config: MCTSConfig object with algorithm parameters
        """
        self.config = config
        self.root: Optional[MCTSNode] = None

    def search(self, root_state) -> Tuple[int, int]:
        """
        Run MCTS search to find best move.

        Args:
            root_state: Current GameState to search from

        Returns:
            Best move as (row, col) tuple (1-based indexing)
        """
        # Create root node
        self.root = MCTSNode(state=root_state)

        # Run iterations
        for _ in range(self.config.iterations):
            # 1. Selection - traverse tree
            node = self._select(self.root)

            # 2. Expansion - add new child if not terminal
            if not node.is_terminal() and node.visits > 0:
                node = self._expand(node)

            # 3. Simulation - random playout
            result = self._simulate(node)

            # 4. Backpropagation - update statistics
            self._backpropagate(node, result)

        # Return best move (most visited)
        return self._best_move()

    def _select(self, node: MCTSNode) -> MCTSNode:
        """
        Selection phase: traverse tree using UCT until we find unexpanded node or terminal.

        Args:
            node: Starting node (usually root)

        Returns:
            Selected node for expansion/simulation
        """
        while not node.is_terminal():
            if not node.is_fully_expanded():
                return node
            else:
                node = node.best_child(self.config.exploration_c)
        return node

    def _expand(self, node: MCTSNode) -> MCTSNode:
        """
        Expansion phase: add new child node.

        Args:
            node: Node to expand

        Returns:
            Newly created child node
        """
        return node.expand()

    def _simulate(self, node: MCTSNode) -> float:
        """
        Simulation phase: random playout from current state.

        Args:
            node: Node to simulate from

        Returns:
            Result from perspective of node.player (1.0 = win, 0.0 = loss, 0.5 = draw)
        """
        state = node.state
        depth = 0

        # Random playout until terminal or depth limit
        while state.game_status == "ongoing" and depth < self.config.rollout_depth:
            legal_moves = state.legal_moves()
            if not legal_moves:
                break

            # Random move
            move = random.choice(legal_moves)
            state = state.make_move(move[0], move[1])
            depth += 1

        # Evaluate result from perspective of the player who moved to reach node
        if state.game_status == "win":
            # If the player who moved to this node won
            if state.winner == node.player:
                return 1.0
            else:
                return 0.0
        elif state.game_status == "draw":
            return 0.5
        else:
            # Game not finished (depth limit reached) - heuristic evaluation
            return 0.5

    def _backpropagate(self, node: MCTSNode, result: float):
        """
        Backpropagation phase: update node statistics up the tree.

        Args:
            node: Leaf node to start from
            result: Simulation result
        """
        while node is not None:
            # Update statistics
            # Note: we flip result perspective as we go up (alternating players)
            node.update(result)
            result = 1.0 - result  # Flip perspective for parent
            node = node.parent

    def _best_move(self) -> Tuple[int, int]:
        """
        Select best move based on visit counts.

        Returns:
            Move with highest visit count (1-based indexing)
        """
        if not self.root.children:
            # No children (shouldn't happen), return random legal move
            legal_moves = self.root.state.legal_moves()
            return random.choice(legal_moves) if legal_moves else (1, 1)

        # Most visited child
        best_child = max(self.root.children.values(), key=lambda child: child.visits)
        return best_child.move

    def get_move_statistics(self) -> Dict[Tuple[int, int], Dict]:
        """
        Get detailed statistics for each move from root.

        Returns:
            Dictionary mapping moves to their statistics
        """
        stats = {}
        for move, child in self.root.children.items():
            stats[move] = {
                "visits": child.visits,
                "wins": child.wins,
                "win_rate": child.wins / child.visits if child.visits > 0 else 0.0,
                "uct_value": child.uct_value(self.config.exploration_c) if child.parent else 0.0
            }
        return stats

    def get_best_move_eval(self) -> float:
        """
        Get evaluation of best move (win rate).

        Returns:
            Win rate of best move (0.0 to 1.0)
        """
        if not self.root.children:
            return 0.5

        best_child = max(self.root.children.values(), key=lambda child: child.visits)
        return best_child.wins / best_child.visits if best_child.visits > 0 else 0.5
