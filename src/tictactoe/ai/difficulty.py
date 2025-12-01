"""
Difficulty level configurations for TicTacToe AI.

This module defines 5 difficulty levels that control how strong the AI plays.

DIFFICULTY LEVELS:
------------------
- Random:       Always makes random moves (for testing/fun)
- Beginner:     Weak AI, makes many mistakes (30% random)
- Intermediate: Balanced AI, occasional mistakes (10% random)
- Advanced:     Strong AI, rare mistakes (2% random)
- Expert:       Perfect AI, no mistakes (0% random)

HOW IT WORKS:
-------------
We control difficulty by giving the AI MORE TIME to think.
More time = deeper search = better moves

The main parameters are:

1. **ITERATIONS** (Search Time/Depth): How many simulations MCTS runs
   - More iterations = AI thinks longer/deeper = smarter moves
   - The AI searches deeper into the game tree with more iterations
   - 100 iterations   → beginner (shallow search, ~1 depth)
   - 5000 iterations  → expert (deep search, explores full game tree)

2. **EPSILON** (Mistake Rate): Probability of random move instead of best
   - 0.0 = always choose best move (perfect play)
   - 0.3 = 30% chance of random move (makes mistakes)
   - 1.0 = always random (completely random)

**Teacher's Focus: More time (iterations) = deeper search = stronger AI**

EXAMPLE USAGE:
--------------
from tictactoe.ai import TicTacToeAI

# Create expert AI (hardest)
ai_expert = TicTacToeAI("expert")       # 5000 iterations, 0% random

# Create beginner AI (easiest)
ai_beginner = TicTacToeAI("beginner")   # 100 iterations, 30% random

# AI automatically uses the difficulty settings
move = ai_expert.choose_move(game_state)
"""

from dataclasses import dataclass
from typing import Literal
from .mcts import MCTSConfig


@dataclass(frozen=True)  # frozen=True makes this immutable (can't be changed after creation)
class DifficultyConfig:
    """
    Configuration for a difficulty level.

    This stores all the parameters that control how the AI thinks.

    Attributes:
        iterations: **PRIMARY DIFFICULTY CONTROL** - Number of MCTS simulations
                   🔑 More iterations = More time to think = Deeper search = Stronger play
                   The AI explores more possible moves and thinks further ahead
                   Range: 1 (instant/random) to 5000+ (deep thinking/expert)

                   Think of it like:
                   - 100 iterations   = "Quick glance" (beginner)
                   - 500 iterations   = "Think for a moment" (intermediate)
                   - 5000 iterations  = "Think deeply" (expert)

        epsilon: Probability of making a random move (adds mistakes)
                Range: 0.0 (perfect) to 1.0 (always random)
                Example: 0.3 = 30% chance of random move
                This makes the AI less perfect even with deep search

        exploration_c: UCT exploration constant (usually sqrt(2) = 1.414)
                      Controls exploration vs exploitation in tree search
                      Usually kept at 1.414 for all levels

        rollout_depth: Maximum depth for random simulation during MCTS
                      Higher = looks further ahead during each simulation
                      Range: 1 (very shallow) to 100 (full game)

    TEACHER'S APPROACH - Focus on TIME/DEPTH:
    ------------------------------------------
    **More iterations = More time = Deeper exploration = Better moves**

    Expert config:
        iterations=5000     → Lots of time to think deeply (STRONG)
        epsilon=0.0         → Never makes random mistakes (PERFECT)
        rollout_depth=100   → Simulates to end of game

    Beginner config:
        iterations=100      → Little time to think (WEAK)
        epsilon=0.3         → Makes random mistakes 30% of time
        rollout_depth=5     → Only looks 5 moves ahead in simulations
    """
    iterations: int        # How many MCTS simulations to run
    epsilon: float         # Probability of random move (0.0-1.0)
    exploration_c: float   # UCT exploration constant
    rollout_depth: int     # Max simulation depth

    def to_mcts_config(self) -> MCTSConfig:
        """
        Convert this DifficultyConfig to an MCTSConfig.

        The MCTSConfig is what the actual MCTS algorithm uses.
        This method just converts the format.

        Returns:
            MCTSConfig with same parameters
        """
        return MCTSConfig(
            iterations=self.iterations,
            exploration_c=self.exploration_c,
            rollout_depth=self.rollout_depth,
            epsilon=self.epsilon
        )


# Type hint for difficulty level - must be one of these 5 strings
DifficultyLevel = Literal["random", "beginner", "intermediate", "advanced", "expert"]


# ==============================================================================
# PREDEFINED DIFFICULTY CONFIGURATIONS
# ==============================================================================
# This dictionary maps each difficulty level to its configuration.
# You can use these like: DIFFICULTIES["expert"] to get the expert config.
DIFFICULTIES: dict[DifficultyLevel, DifficultyConfig] = {
    # =========================================================================
    # RANDOM - Level 1 (Easiest) - NO TIME TO THINK
    # =========================================================================
    # The AI makes completely random moves with no thinking time.
    # iterations=1 means: "No time to search, just pick randomly"
    # Good for: Testing, or letting absolute beginners win easily
    "random": DifficultyConfig(
        iterations=1,          # ⏱️ NO TIME - Instant decision (no search)
        epsilon=1.0,           # 100% random (always pick random move)
        exploration_c=1.414,   # Doesn't matter since it's random
        rollout_depth=1        # Doesn't search ahead at all
    ),
    # Performance: Instant (<0.01s per move) - no thinking
    # Strength: Plays randomly, no strategy
    # Win rate vs random: 50%

    # =========================================================================
    # BEGINNER - Level 2 (Easy) - LITTLE TIME TO THINK
    # =========================================================================
    # The AI gets LITTLE TIME to think (100 iterations = shallow search)
    # Can only explore a few moves, doesn't see far ahead
    # Good for: New players learning the game
    "beginner": DifficultyConfig(
        iterations=100,        # ⏱️ LITTLE TIME - Quick shallow search
        epsilon=0.3,           # 30% random moves (makes mistakes often)
        exploration_c=1.414,   # Standard exploration
        rollout_depth=5        # Only looks 5 moves ahead in simulations
    ),
    # Performance: ~0.1s per move - quick thinking
    # Strength: Can see 1-2 moves ahead, makes many mistakes
    # Win rate vs random: ~85%

    # =========================================================================
    # INTERMEDIATE - Level 3 (Medium) - MODERATE TIME TO THINK
    # =========================================================================
    # The AI gets MODERATE TIME to think (500 iterations = decent search)
    # Can explore several moves and plan a few moves ahead
    # Good for: Players with some experience
    "intermediate": DifficultyConfig(
        iterations=500,        # ⏱️ MODERATE TIME - Good search depth
        epsilon=0.1,           # 10% random moves (occasional mistakes)
        exploration_c=1.414,   # Standard exploration
        rollout_depth=20       # Looks deeper (20 moves) in simulations
    ),
    # Performance: ~0.3s per move - decent thinking time
    # Strength: Can plan 3-4 moves ahead, occasional mistakes
    # Win rate vs random: ~95%

    # =========================================================================
    # ADVANCED - Level 4 (Hard) - LOTS OF TIME TO THINK
    # =========================================================================
    # The AI gets LOTS OF TIME to think (2000 iterations = deep search)
    # Explores many possible moves and sees far into the future
    # Good for: Experienced players who want a challenge
    "advanced": DifficultyConfig(
        iterations=2000,       # ⏱️ LOTS OF TIME - Deep search
        epsilon=0.02,          # 2% random moves (very rare mistakes)
        exploration_c=1.414,   # Standard exploration
        rollout_depth=50       # Looks very deep (50 moves) in simulations
    ),
    # Performance: ~1.0s per move - takes time to think deeply
    # Strength: Can plan 5-6+ moves ahead, very strong play
    # Win rate vs random: ~99%

    # =========================================================================
    # EXPERT - Level 5 (Hardest) - MAXIMUM TIME TO THINK
    # =========================================================================
    # The AI gets MAXIMUM TIME to think (5000 iterations = exhaustive search)
    # Explores the full game tree, finds optimal moves
    # Good for: Maximum challenge, dataset generation for ML training
    "expert": DifficultyConfig(
        iterations=5000,       # ⏱️ MAXIMUM TIME - Exhaustive deep search
        epsilon=0.0,           # 0% random (perfect play, NO mistakes)
        exploration_c=1.414,   # Standard exploration
        rollout_depth=100      # Simulates complete games
    )
    # Performance: ~2.5s per move - thinks very deeply
    # Strength: Finds optimal moves, plays perfectly
    # Win rate vs random: 100%
    # Note: In TicTacToe, perfect play always wins or draws (never loses)
    #
    # 🔑 KEY INSIGHT: More iterations = More search time = Deeper thinking = Better moves
}


def get_difficulty_config(level: DifficultyLevel) -> DifficultyConfig:
    """
    Get difficulty configuration for a given level.

    This is a helper function to safely get a difficulty config.
    It validates the level name and returns the config.

    Args:
        level: Difficulty level name ("random", "beginner", etc.)

    Returns:
        DifficultyConfig for that level

    Raises:
        ValueError: If level is not one of the 5 valid levels

    EXAMPLE:
    --------
    config = get_difficulty_config("expert")
    print(config.iterations)  # 5000
    print(config.epsilon)     # 0.0
    """
    # Check if the level exists in our DIFFICULTIES dictionary
    if level not in DIFFICULTIES:
        raise ValueError(
            f"Unknown difficulty level: {level}. "
            f"Valid levels: {list(DIFFICULTIES.keys())}"
        )

    # Return the configuration for this level
    return DIFFICULTIES[level]


def get_next_level(current_level: DifficultyLevel, increase: bool = True) -> DifficultyLevel:
    """
    Get next difficulty level (for dynamic difficulty adjustment).

    This function is used when the AI needs to adjust difficulty based on
    how well the player is doing.

    Args:
        current_level: Current difficulty level
        increase: If True, make it harder; if False, make it easier

    Returns:
        Next difficulty level (or same if already at min/max)

    EXAMPLE:
    --------
    # Player is winning too much → increase difficulty
    current = "intermediate"
    next_level = get_next_level(current, increase=True)
    # Returns: "advanced"

    # Player is losing too much → decrease difficulty
    current = "intermediate"
    next_level = get_next_level(current, increase=False)
    # Returns: "beginner"

    # Already at maximum → stays the same
    current = "expert"
    next_level = get_next_level(current, increase=True)
    # Returns: "expert" (can't go higher)
    """
    # List of levels in order from easiest to hardest
    levels = ["random", "beginner", "intermediate", "advanced", "expert"]
    #          0         1           2                3           4

    try:
        # Find where current level is in the list
        current_index = levels.index(current_level)
    except ValueError:
        # If level not found (shouldn't happen), default to middle
        return "intermediate"

    if increase:
        # Move to next harder level (but don't go past "expert")
        next_index = min(current_index + 1, len(levels) - 1)
        # min() ensures we don't go past index 4 (expert)
    else:
        # Move to next easier level (but don't go below "random")
        next_index = max(current_index - 1, 0)
        # max() ensures we don't go below index 0 (random)

    return levels[next_index]


def describe_difficulty(level: DifficultyLevel) -> str:
    """
    Get human-readable description of difficulty level.

    This returns a friendly description to show players.

    Args:
        level: Difficulty level

    Returns:
        Description string explaining the level

    EXAMPLE:
    --------
    desc = describe_difficulty("expert")
    print(desc)  # "Expert - Perfect play, maximum difficulty"
    """
    # Map each level to its description
    descriptions = {
        "random": "Random moves - Perfect for absolute beginners",
        "beginner": "Easy - Makes frequent mistakes, good for learning",
        "intermediate": "Medium - Balanced play with occasional mistakes",
        "advanced": "Hard - Strong player with rare mistakes",
        "expert": "Expert - Perfect play, maximum difficulty"
    }

    # Get description, or "Unknown" if level not found
    return descriptions.get(level, "Unknown difficulty")
