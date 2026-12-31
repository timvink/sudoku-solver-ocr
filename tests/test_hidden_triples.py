from sudoku_solver_tim.strategies import (
    hidden_pairs,
    hidden_triples,
    naked_pairs,
    naked_triples,
)
from tests.helpers import changed_cells, empty_puzzle


def test_find_hidden_triples():
    """
    Test cases for hidden triples strategy.
    Examples from https://www.sudokuoftheday.com/techniques/hidden-pairs-triples
    """

    # Test case 1: Hidden triple for 3,4,7
    puzzle = empty_puzzle()
    row = puzzle.rows[0]
    row.cells[0].markup = {1, 3, 7}  # first cell in hidden triple
    row.cells[1].value = 9
    row.cells[1].markup = set()
    row.cells[2].markup = {1, 8}
    row.cells[3].markup = {3, 4, 7}  # second cell in hidden triple
    row.cells[4].value = 2
    row.cells[4].markup = set()
    row.cells[5].markup = {3, 4, 7}  # third cell in hidden triple
    row.cells[6].markup = {1, 5, 8}
    row.cells[7].markup = {5, 6}
    row.cells[8].markup = {1, 6}

    # First verify that naked pairs, hidden pairs, and naked triples don't find this
    updated_cells = changed_cells(naked_pairs, puzzle)
    assert len(updated_cells) == 0, "Naked pairs should not identify a hidden triple"
    updated_cells = changed_cells(hidden_pairs, puzzle)
    assert len(updated_cells) == 0, "Hidden pairs should not identify a hidden triple"
    updated_cells = changed_cells(naked_triples, puzzle)
    assert len(updated_cells) == 0, "Naked triples should not identify a hidden triple"

    # Then verify that hidden triples finds it
    updated_cells = changed_cells(hidden_triples, puzzle)
    assert len(updated_cells) == 1  # Only cell 0 needs updating
    assert row.cells[0].markup == {3, 7}  # Remove 1
    assert row.cells[3].markup == {3, 4, 7}  # Already correct
    assert row.cells[5].markup == {3, 4, 7}  # Already correct

    # Test case 2: Hidden triple for 1,3,9
    puzzle = empty_puzzle()
    row = puzzle.rows[0]
    row.cells[0].markup = {2, 5, 6}
    row.cells[1].markup = {2, 5, 6}
    row.cells[2].markup = {2, 5, 6, 7}
    row.cells[3].markup = {1, 3, 6, 7, 8, 9}  # hidden triple
    row.cells[4].markup = {2, 8}
    row.cells[5].markup = {1, 2, 3, 7, 9}  # hidden triple
    row.cells[6].value = 4
    row.cells[6].markup = set()
    row.cells[7].markup = {1, 3, 7, 8}  # hidden triple
    row.cells[8].markup = {5, 7, 8}

    # First verify that naked pairs, hidden pairs, and naked triples don't find this
    updated_cells = changed_cells(naked_pairs, puzzle)
    assert len(updated_cells) == 0, "Naked pairs should not identify a hidden triple"
    updated_cells = changed_cells(hidden_pairs, puzzle)
    assert len(updated_cells) == 0, "Hidden pairs should not identify a hidden triple"
    updated_cells = changed_cells(naked_triples, puzzle)
    assert len(updated_cells) == 0, "Naked triples should not identify a hidden triple"

    # Then verify that hidden triples finds it
    updated_cells = changed_cells(hidden_triples, puzzle)
    assert len(updated_cells) == 3  # All three cells need updating
    assert row.cells[3].markup == {1, 3, 9}  # Remove 6,7,8
    assert row.cells[5].markup == {1, 3, 9}  # Remove 2,7
    assert row.cells[7].markup == {1, 3}  # Remove 7,8
