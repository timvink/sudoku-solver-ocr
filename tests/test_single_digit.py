from sudoku_solver_tim.strategies import simple_colouring, skyscraper, two_string_kite
from tests.helpers import cells_with, confine, empty_puzzle


def test_skyscraper():
    puzzle = empty_puzzle()
    confine(puzzle, 5, puzzle.rows[0], keep=[1, 6])
    confine(puzzle, 5, puzzle.rows[5], keep=[1, 7])
    before = cells_with(puzzle, 5)

    assert skyscraper(puzzle)

    assert before - cells_with(puzzle, 5) == {(3, 6), (4, 6), (1, 7), (2, 7)}


def test_two_string_kite():
    puzzle = empty_puzzle()
    confine(puzzle, 5, puzzle.rows[0], keep=[1, 7])
    confine(puzzle, 5, puzzle.columns[2], keep=[1, 6])
    before = cells_with(puzzle, 5)

    assert two_string_kite(puzzle)

    assert before - cells_with(puzzle, 5) == {(6, 7)}


def test_simple_colouring_removes_a_candidate_that_sees_both_colours():
    puzzle = empty_puzzle()
    confine(puzzle, 5, puzzle.rows[0], keep=[0, 4])
    confine(puzzle, 5, puzzle.columns[4], keep=[0, 5])
    # Block 5 keeps r4c4 and r6c5.
    confine(puzzle, 5, puzzle.blocks[4], keep=[0, 7])
    before = cells_with(puzzle, 5)

    assert simple_colouring(puzzle)

    assert before - cells_with(puzzle, 5) == {(3, 0)}
