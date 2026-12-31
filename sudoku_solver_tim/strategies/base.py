from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import replace
from typing import TYPE_CHECKING

from sudoku_solver_tim.step import Step

if TYPE_CHECKING:
    from sudoku_solver_tim.puzzle import Cell, Puzzle

Finder = Callable[["Puzzle"], Iterator[Step]]


class Strategy:
    """
    A solving technique.

    `find` lists the moves the technique sees, without changing the puzzle.
    Calling the strategy makes those moves until it sees no more.
    """

    def __init__(self, name: str, level: str, finder: Finder) -> None:
        self.name = name
        self.level = level
        self._finder = finder

    def __repr__(self) -> str:
        return f"Strategy({self.name!r})"

    def find(self, p: Puzzle, digits: Iterable[int] | None = None) -> Iterator[Step]:
        """
        Args:
            p: The puzzle to look at.
            digits: Only return moves about these digits. Defaults to all digits.
        """
        wanted = None if digits is None else set(digits)
        for step in self._finder(p):
            if wanted is None or wanted >= set(step.digits):
                yield replace(step, technique=self.name)

    def __call__(self, p: Puzzle, digits: Iterable[int] | None = None) -> bool:
        """Make every move the technique finds. Returns whether there was one."""
        progress = False
        digits = None if digits is None else list(digits)
        while step := next(self.find(p, digits), None):
            p.apply(step)
            progress = True
        return progress


def common_peers(*cells: Cell) -> list[Cell]:
    """The cells that see every one of the given cells."""
    first, *rest = cells
    return [c for c in first.peers if all(c.sees(o) for o in rest)]
