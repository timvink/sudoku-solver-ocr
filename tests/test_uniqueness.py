from sudoku_solver_tim.puzzle import Puzzle
from sudoku_solver_tim.strategies import bug, unique_rectangle
from tests.helpers import cells_with, confine, empty_puzzle, set_candidates

FLOOR = {(0, 0): {2, 3}, (0, 3): {2, 3}}


def test_unique_rectangle_type_1():
    puzzle = empty_puzzle(unique=True)
    set_candidates(puzzle, {**FLOOR, (1, 0): {2, 3}, (1, 3): {1, 2, 3}})

    assert unique_rectangle(puzzle)

    assert puzzle.cell(1, 3).markup == {1}


def test_unique_rectangle_type_2():
    puzzle = empty_puzzle(unique=True)
    set_candidates(puzzle, {**FLOOR, (1, 0): {2, 3, 5}, (1, 3): {2, 3, 5}})
    before = cells_with(puzzle, 5)

    assert unique_rectangle(puzzle)

    assert before - cells_with(puzzle, 5) == {(1, c) for c in (1, 2, 4, 5, 6, 7, 8)}


def test_unique_rectangle_type_4():
    puzzle = empty_puzzle(unique=True)
    set_candidates(puzzle, {**FLOOR, (1, 0): {2, 3, 5, 6}, (1, 3): {2, 3, 7}})
    confine(puzzle, 2, puzzle.rows[1], keep=[0, 3])

    assert unique_rectangle(puzzle)

    assert puzzle.cell(1, 0).markup == {2, 5, 6}
    assert puzzle.cell(1, 3).markup == {2, 7}


def test_unique_rectangle_needs_two_blocks():
    puzzle = empty_puzzle(unique=True)
    set_candidates(
        puzzle, {(0, 0): {2, 3}, (0, 1): {2, 3}, (1, 0): {2, 3}, (1, 1): {1, 2, 3}}
    )

    assert not unique_rectangle(puzzle)


def test_uniqueness_is_not_assumed_for_a_puzzle_with_more_solutions():
    puzzle = empty_puzzle()
    set_candidates(puzzle, {**FLOOR, (1, 0): {2, 3}, (1, 3): {1, 2, 3}})

    assert not unique_rectangle(puzzle)
    assert not bug(puzzle)


def test_bug():
    """Every empty cell has two candidates, except r9c4 with 1, 5 and 7."""
    puzzle = Puzzle.from_string(
        "974285163186347925532691784713..2.984258.9...698.73.5.841.26..9257934816369..8.4."
    )
    assert puzzle.cell(8, 3).markup == {1, 5, 7}

    step = next(bug.find(puzzle))

    assert step.placements == ((8, 3, 5),)
    assert puzzle.solution is not None and puzzle.solution[8][3] == 5
