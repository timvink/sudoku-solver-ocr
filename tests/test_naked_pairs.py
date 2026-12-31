from sudoku_solver_tim.strategies import naked_pairs
from tests.helpers import changed_cells, empty_puzzle


def test_find_naked_pairs():
    """
    Test cases for naked pairs strategy.
    Examples from https://www.sudokuoftheday.com/techniques/naked-pairs-triples
    """
    # Test case 1: Perfect naked pair
    puzzle = empty_puzzle()
    row = puzzle.rows[0]
    row.cells[0].value = 9
    row.cells[0].markup = set()
    row.cells[1].value = 8
    row.cells[1].markup = set()
    row.cells[2].value = 7
    row.cells[2].markup = set()
    row.cells[3].markup = {1, 2}
    row.cells[4].markup = {1, 2}
    row.cells[5].markup = {1, 2, 3, 4, 5, 6}
    row.cells[6].markup = {1, 2, 3, 4, 5, 6}
    row.cells[7].markup = {1, 2, 3, 4, 5, 6}
    row.cells[8].markup = {3, 4, 5, 6}

    assert 1 in row.cells[5].markup
    assert 2 in row.cells[5].markup
    updated_cells = changed_cells(naked_pairs, puzzle)
    assert len(updated_cells) == 3
    assert 1 not in row.cells[5].markup
    assert 2 not in row.cells[5].markup

    # Test case 2: Example from the article
    puzzle = empty_puzzle()
    row = puzzle.rows[0]
    row.cells[0].markup = {1, 3, 6, 9}
    row.cells[1].markup = {1, 5}
    row.cells[2].value = 4
    row.cells[2].markup = set()
    row.cells[3].markup = {3, 6, 9}
    row.cells[4].value = 8
    row.cells[4].markup = set()
    row.cells[5].value = 7
    row.cells[5].markup = set()
    row.cells[6].markup = {1, 5}
    row.cells[7].markup = {1, 6}
    row.cells[8].value = 2
    row.cells[8].markup = set()

    updated_cells = changed_cells(naked_pairs, puzzle)
    assert len(updated_cells) == 2
    assert 1 not in row.cells[0].markup
    assert 1 not in row.cells[7].markup

    # Test case 3: Another example with different markup combinations
    puzzle = empty_puzzle()
    row = puzzle.rows[0]
    row.cells[0].value = 9
    row.cells[0].markup = set()
    row.cells[1].value = 8
    row.cells[1].markup = set()
    row.cells[2].value = 7
    row.cells[2].markup = set()
    row.cells[3].markup = {2, 3}
    row.cells[4].markup = {2, 3}
    row.cells[5].markup = {1, 2, 3, 4, 5, 6}
    row.cells[6].markup = {1, 2, 3, 4, 5, 6}
    row.cells[7].markup = {1, 2, 3, 4, 5, 6}
    row.cells[8].markup = {1, 4, 5, 6}

    updated_cells = changed_cells(naked_pairs, puzzle)
    assert len(updated_cells) == 3
    assert 2 not in row.cells[5].markup
    assert 3 not in row.cells[5].markup
