from sudoku_solver_tim.strategies import w_wing, xy_wing, xyz_wing
from tests.helpers import cells_with, confine, empty_puzzle, set_candidates


def test_xy_wing():
    puzzle = empty_puzzle()
    set_candidates(puzzle, {(0, 0): {1, 2}, (0, 4): {1, 3}, (4, 0): {2, 3}})
    before = cells_with(puzzle, 3)

    assert xy_wing(puzzle)

    assert before - cells_with(puzzle, 3) == {(4, 4)}


def test_xyz_wing():
    puzzle = empty_puzzle()
    set_candidates(puzzle, {(0, 0): {1, 2, 3}, (0, 1): {1, 3}, (4, 0): {2, 3}})
    before = cells_with(puzzle, 3)

    assert xyz_wing(puzzle)

    assert before - cells_with(puzzle, 3) == {(1, 0), (2, 0)}


def test_w_wing():
    puzzle = empty_puzzle()
    set_candidates(puzzle, {(0, 0): {1, 2}, (4, 5): {1, 2}})
    confine(puzzle, 1, puzzle.rows[8], keep=[0, 5])
    before = cells_with(puzzle, 2)

    assert w_wing(puzzle)

    assert before - cells_with(puzzle, 2) == {(0, 5), (4, 0)}


def test_w_wing_needs_the_link():
    puzzle = empty_puzzle()
    set_candidates(puzzle, {(0, 0): {1, 2}, (4, 5): {1, 2}})

    assert not w_wing(puzzle)
