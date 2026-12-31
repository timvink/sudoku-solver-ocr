from sudoku_solver_tim.strategies import jellyfish, swordfish, x_wings
from tests.helpers import cells_with, confine, empty_puzzle


def test_swordfish_with_three_places_in_each_row():
    puzzle = empty_puzzle()
    for row in (0, 3, 6):
        confine(puzzle, 7, puzzle.rows[row], keep=[0, 4, 8])

    assert not x_wings(puzzle)
    assert swordfish(puzzle)

    for column in (0, 4, 8):
        places = [c.row_id for c in puzzle.columns[column].positions(7)]
        assert places == [0, 3, 6]
    assert len(puzzle.columns[1].positions(7)) == 6


def test_jellyfish():
    puzzle = empty_puzzle()
    for row, columns in {0: [1, 3], 2: [3, 6], 5: [6, 8], 7: [1, 8]}.items():
        confine(puzzle, 7, puzzle.rows[row], keep=columns)
    before = cells_with(puzzle, 7)

    assert not x_wings(puzzle)
    assert not swordfish(puzzle)
    assert jellyfish(puzzle)

    removed = before - cells_with(puzzle, 7)
    assert removed == {
        (row, column) for row in (1, 3, 4, 6, 8) for column in (1, 3, 6, 8)
    }
