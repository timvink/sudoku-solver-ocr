from sudoku_solver_tim.strategies import (
    hidden_pairs,
    hidden_quads,
    hidden_triples,
    naked_quads,
)
from tests.helpers import changed_cells, empty_puzzle


def test_find_hidden_quads():
    """
    Test cases for hidden quads strategy.
    Examples from https://www.sudokuoftheday.com/techniques/hidden-pairs-triples
    """
    # Test case 1: Hidden quad for 1,2,3,4
    puzzle = empty_puzzle()
    row = puzzle.rows[0]
    row.cells[0].markup = {5, 6, 7, 8, 9}
    row.cells[1].markup = {5, 6, 7, 8, 9}
    row.cells[2].markup = {5, 6, 7, 8, 9}
    row.cells[3].markup = {1, 2, 3, 4, 5, 6, 7, 8, 9}  # first cell in hidden quad
    row.cells[4].markup = {1, 2, 3, 4, 5, 6, 7, 8, 9}  # second cell in hidden quad
    row.cells[5].markup = {1, 2, 3, 4, 5, 6, 7, 8, 9}  # third cell in hidden quad
    row.cells[6].markup = {1, 2, 3, 4, 5, 6, 7, 8, 9}  # fourth cell in hidden quad
    row.cells[7].markup = {5, 6, 7, 8, 9}
    row.cells[8].markup = {5, 6, 7, 8, 9}

    # First verify that other strategies don't find this
    updated_cells = changed_cells(hidden_pairs, puzzle)
    assert len(updated_cells) == 0, "Hidden pairs should not identify a quad as a pair"
    updated_cells = changed_cells(hidden_triples, puzzle)
    assert len(updated_cells) == 0, (
        "Hidden triples should not identify a quad as a triple"
    )
    updated_cells = changed_cells(naked_quads, puzzle)
    assert len(updated_cells) == 0, "Naked quads should not identify a hidden quad"

    # Then verify that hidden quads finds it
    updated_cells = changed_cells(hidden_quads, puzzle)
    assert len(updated_cells) == 4  # All four cells should be updated
    assert row.cells[3].markup == {1, 2, 3, 4}
    assert row.cells[4].markup == {1, 2, 3, 4}
    assert row.cells[5].markup == {1, 2, 3, 4}
    assert row.cells[6].markup == {1, 2, 3, 4}

    # Test case 2: Hidden quad for 5,6,7,8
    puzzle = empty_puzzle()
    row = puzzle.rows[0]
    row.cells[0].markup = {1, 2, 3, 4, 9}
    row.cells[1].markup = {1, 2, 3, 4, 9}
    row.cells[2].markup = {1, 2, 3, 4, 9}
    row.cells[3].markup = {1, 2, 3, 4, 5, 6, 7, 8, 9}
    row.cells[4].markup = {1, 2, 3, 4, 5, 6, 7, 8, 9}
    row.cells[5].markup = {1, 2, 3, 4, 5, 6, 7, 8, 9}
    row.cells[6].markup = {1, 2, 3, 4, 5, 6, 7, 8, 9}
    row.cells[7].markup = {1, 2, 3, 4, 9}
    row.cells[8].markup = {1, 2, 3, 4, 9}

    # First verify that other strategies don't find this
    updated_cells = changed_cells(hidden_pairs, puzzle)
    assert len(updated_cells) == 0, "Hidden pairs should not identify a quad as a pair"
    updated_cells = changed_cells(hidden_triples, puzzle)
    assert len(updated_cells) == 0, (
        "Hidden triples should not identify a quad as a triple"
    )
    updated_cells = changed_cells(naked_quads, puzzle)
    assert len(updated_cells) == 0, "Naked quads should not identify a hidden quad"

    # Then verify that hidden quads finds it
    updated_cells = changed_cells(hidden_quads, puzzle)
    assert len(updated_cells) == 4  # All four cells should be updated
    assert row.cells[3].markup == {5, 6, 7, 8}
    assert row.cells[4].markup == {5, 6, 7, 8}
    assert row.cells[5].markup == {5, 6, 7, 8}
    assert row.cells[6].markup == {5, 6, 7, 8}

    # Test case 3: Another example with hidden quad
    # From https://www.sudokuoftheday.com/techniques/hidden-pairs-triples
    puzzle = empty_puzzle()
    row = puzzle.rows[0]
    row.cells[0].markup = {5, 8, 9}  # first cell in hidden quad 1, 2, 8, 9
    row.cells[1].markup = {1, 4, 5, 8}  # second cell in hidden quad 1, 2, 8, 9
    row.cells[2].markup = {4, 5}
    row.cells[3].markup = {1, 2}  # third cell in hidden quad 1, 2, 8, 9
    row.cells[4].markup = {2, 5, 9}  # fourth cell in hidden quad 1, 2, 8, 9
    row.cells[5].markup = {5, 6, 7}
    row.cells[6].markup = {4, 5, 7}
    row.cells[7].markup = {3, 4, 5, 6}
    row.cells[8].markup = {3, 4, 5, 7}

    # First verify that other strategies don't find this
    updated_cells = changed_cells(hidden_pairs, puzzle)
    assert len(updated_cells) == 0, "Hidden pairs should not identify a quad as a pair"
    updated_cells = changed_cells(hidden_triples, puzzle)
    assert len(updated_cells) == 0, (
        "Hidden triples should not identify a quad as a triple"
    )
    updated_cells = changed_cells(naked_quads, puzzle)
    assert len(updated_cells) == 0, "Naked quads should not identify a hidden quad"

    # Then verify that hidden quads finds it
    updated_cells = changed_cells(hidden_quads, puzzle)

    for cell in row:
        print(cell.markup)

    assert row.cells[0].markup == {8, 9}
    assert row.cells[1].markup == {1, 8}
    assert row.cells[3].markup == {1, 2}
    assert row.cells[4].markup == {2, 9}
    assert len(updated_cells) == 3
