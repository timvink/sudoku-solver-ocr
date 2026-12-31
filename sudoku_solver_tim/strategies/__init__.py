from functools import partial

from sudoku_solver_tim.strategies.base import Strategy
from sudoku_solver_tim.strategies.brute_force import find_brute_force
from sudoku_solver_tim.strategies.chains import find_forcing_chains, find_xy_chains
from sudoku_solver_tim.strategies.fish import find_fish
from sudoku_solver_tim.strategies.intersections import (
    find_candidate_lines,
    find_line_pairs,
)
from sudoku_solver_tim.strategies.single_digit import (
    find_simple_colouring,
    find_skyscrapers,
    find_two_string_kites,
)
from sudoku_solver_tim.strategies.singles import (
    find_single_candidates,
    find_single_positions,
)
from sudoku_solver_tim.strategies.subsets import (
    find_hidden_subsets,
    find_naked_subsets,
)
from sudoku_solver_tim.strategies.uniqueness import find_bug, find_unique_rectangles
from sudoku_solver_tim.strategies.wings import (
    find_w_wings,
    find_xy_wings,
    find_xyz_wings,
)

single_candidates = Strategy("Single Candidate", "easy", find_single_candidates)
single_position = Strategy("Single Position", "easy", find_single_positions)
candidate_lines = Strategy("Candidate Lines", "medium", find_candidate_lines)
double_pairs = Strategy(
    "Double Pairs", "medium", partial(find_line_pairs, pairs_only=True)
)
multiple_lines = Strategy(
    "Multiple Lines", "medium", partial(find_line_pairs, pairs_only=False)
)
naked_pairs = Strategy("Naked Pairs", "advanced", partial(find_naked_subsets, size=2))
hidden_pairs = Strategy(
    "Hidden Pairs", "advanced", partial(find_hidden_subsets, size=2)
)
naked_triples = Strategy(
    "Naked Triples", "advanced", partial(find_naked_subsets, size=3)
)
hidden_triples = Strategy(
    "Hidden Triples", "advanced", partial(find_hidden_subsets, size=3)
)
naked_quads = Strategy("Naked Quads", "advanced", partial(find_naked_subsets, size=4))
hidden_quads = Strategy(
    "Hidden Quads", "advanced", partial(find_hidden_subsets, size=4)
)
x_wings = Strategy("X-Wings", "master", partial(find_fish, size=2))
unique_rectangle = Strategy("Unique Rectangle", "master", find_unique_rectangles)
bug = Strategy("BUG+1", "master", find_bug)
skyscraper = Strategy("Skyscraper", "master", find_skyscrapers)
two_string_kite = Strategy("Two-String Kite", "master", find_two_string_kites)
xy_wing = Strategy("XY-Wing", "master", find_xy_wings)
swordfish = Strategy("Swordfish", "master", partial(find_fish, size=3))
xyz_wing = Strategy("XYZ-Wing", "master", find_xyz_wings)
w_wing = Strategy("W-Wing", "master", find_w_wings)
simple_colouring = Strategy("Simple Colouring", "master", find_simple_colouring)
jellyfish = Strategy("Jellyfish", "master", partial(find_fish, size=4))
xy_chain = Strategy("XY-Chain", "master", find_xy_chains)
forcing_chains = Strategy("Forcing Chains", "master", find_forcing_chains)
brute_force = Strategy("Brute Force", "master", find_brute_force)

# In order of difficulty: a puzzle is solved with the easiest move available.
STRATEGIES = [
    single_candidates,
    single_position,
    candidate_lines,
    double_pairs,
    multiple_lines,
    naked_pairs,
    hidden_pairs,
    naked_triples,
    hidden_triples,
    naked_quads,
    hidden_quads,
    x_wings,
    unique_rectangle,
    bug,
    skyscraper,
    two_string_kite,
    xy_wing,
    swordfish,
    xyz_wing,
    w_wing,
    simple_colouring,
    jellyfish,
    xy_chain,
    forcing_chains,
    brute_force,
]

STRATEGY_NAMES = {strategy.name: strategy for strategy in STRATEGIES}
