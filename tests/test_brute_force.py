import pytest

from sudoku_solver_tim.backtracking import solutions
from sudoku_solver_tim.puzzle import Puzzle
from sudoku_solver_tim.strategies import brute_force, single_candidates
from tests.helpers import SITE_EXAMPLES


def test_one_brute_force_example():
    """
    Test that we can solve one example using brute force only.
    """
    grid = [
        [1, 9, 5, 3, 6, 7, 2, 4, 8],
        [0, 7, 8, 0, 5, 0, 3, 6, 9],
        [3, 0, 6, 0, 9, 8, 1, 5, 7],
        [0, 0, 3, 7, 8, 0, 5, 9, 0],
        [7, 0, 9, 0, 0, 5, 0, 0, 6],
        [5, 8, 4, 9, 0, 6, 7, 1, 0],
        [8, 3, 2, 5, 4, 9, 6, 7, 1],
        [9, 0, 7, 0, 1, 3, 0, 2, 5],
        [0, 5, 1, 0, 7, 2, 9, 0, 0],
    ]
    p = Puzzle(grid)
    assert brute_force(p)
    assert p.is_solved()
    assert "Brute Force" in p.strategies_used

    p = Puzzle(grid)
    p.solve(strategies=[brute_force])
    assert "Brute Force" in p.strategies_used
    assert p.is_solved()


N_PUZZLE_TO_TEST = 10


@pytest.mark.parametrize(
    "strategies, puzzle, url",
    [
        (ex["strategies"], ex["puzzle"], ex["url"])
        for ex in SITE_EXAMPLES[:N_PUZZLE_TO_TEST]
    ],
)
def test_brute_force(strategies, puzzle, url):
    """
    Test cases for brute force strategy.
    """
    # We should be able to solve all the examples using brute force only.
    p = Puzzle(puzzle)
    # Constrain strategies to only the ones in the strategies list
    p.solve(strategies=[brute_force])
    assert "Brute Force" in p.strategies_used
    assert p.is_solved()


def test_brute_force_follows_changes_made_by_hand():
    """The first solution of an empty grid starts with 1, which is ruled out here."""
    puzzle = Puzzle([[0] * 9 for _ in range(9)])
    assert puzzle.solution is not None and puzzle.solution[0][0] == 1
    puzzle.cell(0, 0).remove_markup(1)
    puzzle.cell(0, 1).set_solution(1)

    assert puzzle.solve([brute_force])
    assert puzzle.grid[0][:2] != [1, 1]


def test_solutions_are_counted_up_to_a_limit():
    empty = [[0] * 9 for _ in range(9)]

    assert solutions(empty, limit=0) == []
    assert len(solutions(empty, limit=1)) == 1
    assert len(solutions(empty, limit=3)) == 3
    only_nine = [1 << 9] + [0b1111111110] * 80
    assert solutions(empty, limit=1, allowed=only_nine)[0][0][0] == 9


def test_a_strategy_takes_its_digits_from_an_iterator():
    solution = solutions([[0] * 9 for _ in range(9)], limit=1)[0]
    solved = Puzzle(solution)
    for cell in solved.rows[0].cells[:2]:
        cell.value, cell.markup = 0, {solution[0][cell.col_id]}

    assert single_candidates(solved, iter(range(1, 10)))
    assert solved.is_solved()
