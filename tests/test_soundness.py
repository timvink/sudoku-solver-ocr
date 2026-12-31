import os

import pytest

from sudoku_solver_tim.puzzle import Puzzle
from sudoku_solver_tim.strategies import STRATEGIES, brute_force
from tests.helpers import GRIDS, SITE_EXAMPLES

# Checking all 2,000 puzzles takes a minute: SOUNDNESS_EVERY=1 uv run pytest
EVERY = int(os.environ.get("SOUNDNESS_EVERY", "40"))
LOGIC = [s for s in STRATEGIES if s is not brute_force]
PUZZLES = [Puzzle(example["puzzle"]).to_string() for example in SITE_EXAMPLES] + GRIDS


@pytest.mark.parametrize("string", PUZZLES[::EVERY])
def test_every_move_agrees_with_the_solution(string):
    puzzle = Puzzle.from_string(string)
    assert puzzle.has_unique_solution
    solution = puzzle.solution
    assert solution is not None

    while step := puzzle.next_step(LOGIC):
        assert step.placements or step.eliminations, step
        for row, column, digit in step.placements:
            assert solution[row][column] == digit, step
        for row, column, digit in step.eliminations:
            assert solution[row][column] != digit, step
        puzzle.apply(step)

    assert puzzle.grid == solution
