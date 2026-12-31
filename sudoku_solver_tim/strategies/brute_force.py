from __future__ import annotations

from collections.abc import Iterator

from sudoku_solver_tim.puzzle import Puzzle
from sudoku_solver_tim.step import Step


def find_brute_force(p: Puzzle) -> Iterator[Step]:
    """
    Take the digit of one cell from a solution found by backtracking.

    It explains nothing, so it is the last resort. It fills the cell with the
    fewest candidates, after which the other techniques often work again.
    """
    unsolved = [c for c in p.cells if not c.is_solved]
    if not unsolved or p.solution is None:
        return
    cell = min(unsolved, key=lambda c: len(c.markup))
    digit = p.solution[cell.row_id][cell.col_id]
    yield Step.build(
        f"No pattern gives the next move. Trying the candidates of this cell "
        f"shows that it is {digit}.",
        place=[(cell, digit)],
        cells=[cell],
        digits=[digit],
    )
