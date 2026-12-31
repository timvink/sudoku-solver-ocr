from __future__ import annotations

from collections.abc import Iterator

from sudoku_solver_tim.backtracking import Grid, solutions
from sudoku_solver_tim.puzzle import Puzzle
from sudoku_solver_tim.step import Step


def find_brute_force(p: Puzzle) -> Iterator[Step]:
    """
    Take the digit of one cell from a solution found by backtracking.

    It explains nothing, so it is the last resort. It fills the cell with the
    fewest candidates, after which the other techniques often work again.
    """
    unsolved = [c for c in p.cells if not c.is_solved]
    if not unsolved:
        return
    solution = p.solution
    if solution is None or not _fits(p, solution):
        # Digits or candidates were changed by hand since the puzzle was made:
        # search again from where the puzzle is now.
        allowed = [sum(1 << d for d in c.markup) for c in p.cells]
        found = solutions(p.grid, limit=1, allowed=allowed)
        if not found:
            return
        solution = found[0]
    cell = min(unsolved, key=lambda c: len(c.markup))
    digit = solution[cell.row_id][cell.col_id]
    yield Step.build(
        f"No pattern gives the next move. Trying the candidates of this cell "
        f"shows that it is {digit}.",
        place=[(cell, digit)],
        cells=[cell],
        digits=[digit],
    )


def _fits(p: Puzzle, solution: Grid) -> bool:
    """Whether the solution agrees with the digits and candidates of the puzzle."""
    return all(
        c.value == digit if c.is_solved else digit in c.markup
        for c in p.cells
        for digit in [solution[c.row_id][c.col_id]]
    )
