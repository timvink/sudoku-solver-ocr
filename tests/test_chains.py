from sudoku_solver_tim.puzzle import Puzzle
from sudoku_solver_tim.strategies import (
    STRATEGIES,
    brute_force,
    forcing_chains,
    xy_chain,
)
from tests.helpers import cells_with, empty_puzzle, set_candidates

# https://www.sudokuoftheday.com/dailypuzzles/2025-03-13/diabolical
DIABOLICAL = (
    "..451..6.........585.....7.19.8........673........2.53.7.....926.........3..245.."
)


def test_xy_chain():
    puzzle = empty_puzzle()
    set_candidates(
        puzzle, {(0, 0): {1, 2}, (0, 5): {2, 3}, (4, 5): {3, 4}, (4, 8): {4, 1}}
    )
    before = cells_with(puzzle, 1)

    step = next(xy_chain.find(puzzle))
    assert step.cells == ((0, 0), (0, 5), (4, 5), (4, 8))
    assert xy_chain(puzzle)

    assert before - cells_with(puzzle, 1) == {(0, 8), (4, 0)}


def test_forcing_chains_removes_a_candidate_that_leads_nowhere():
    puzzle = empty_puzzle()
    # 1 in r1c1 would leave r1c2 and r1c3 with only 2.
    set_candidates(puzzle, {(0, 0): {1, 5}, (0, 1): {1, 2}, (0, 2): {1, 2}})

    step = next(forcing_chains.find(puzzle))

    assert step.eliminations == ((0, 0, 1),)


def test_logic_solves_a_diabolical_puzzle_without_brute_force():
    puzzle = Puzzle.from_string(DIABOLICAL)

    assert puzzle.solve([s for s in STRATEGIES if s is not brute_force])
    assert puzzle.grid == puzzle.solution
