"""
Techniques that rely on the puzzle having exactly one solution.

A pattern that could be filled in two ways cannot appear in such a puzzle, so
whatever keeps the pattern from forming must be true. The techniques find
nothing in a puzzle with more than one solution.

See https://cyrusjavan.com/posts/solving-with-uniqueness/
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import combinations

from sudoku_solver_tim.puzzle import DIGITS, Puzzle
from sudoku_solver_tim.step import Step, join
from sudoku_solver_tim.strategies.base import common_peers


def find_unique_rectangles(p: Puzzle) -> Iterator[Step]:
    """
    Four cells in two rows, two columns and two blocks that all held the same
    two candidates could swap them, giving two solutions.

    - Type 1: three corners hold only the pair. The fourth holds neither digit.
    - Type 2: the other corners share one extra candidate. One of them holds
      it, so a cell that sees them all does not.
    - Type 4: two corners in one line have extras, and one digit of the pair
      fits nowhere else in a house they share. The other digit leaves both.
    """
    if not p.has_unique_solution:
        return
    for row1, row2 in combinations(range(9), 2):
        for col1, col2 in combinations(range(9), 2):
            if (row1 // 3 == row2 // 3) == (col1 // 3 == col2 // 3):
                continue
            corners = [p.cell(r, c) for r in (row1, row2) for c in (col1, col2)]
            if any(c.is_solved for c in corners):
                continue
            common = set.intersection(*(c.markup for c in corners))
            for pair in combinations(sorted(common), 2):
                floor = [c for c in corners if c.markup == set(pair)]
                roof = [c for c in corners if c.markup != set(pair)]
                if not floor or not roof:
                    continue
                both = join(pair)
                if len(roof) == 1:
                    yield Step.build(
                        f"Three corners of this rectangle hold only {both}. If the "
                        f"fourth did too, the puzzle would have two solutions, so "
                        f"it is neither.",
                        eliminate=[(roof[0], d) for d in pair],
                        cells=corners,
                        digits=pair,
                    )
                    continue

                extras = set().union(*(c.markup for c in roof)) - set(pair)
                if len(extras) == 1:
                    (extra,) = extras
                    eliminate = [
                        (c, extra) for c in common_peers(*roof) if extra in c.markup
                    ]
                    if eliminate:
                        yield Step.build(
                            f"Only {extra} keeps this rectangle from holding just "
                            f"{both}, which would give two solutions. One of its "
                            f"corners is {extra}, so a cell that sees them is not.",
                            eliminate=eliminate,
                            cells=corners,
                            digits=[extra],
                        )

                if len(roof) == 2 and roof[0].sees(roof[1]):
                    for house in roof[0].groups:
                        if roof[1] not in house.cells:
                            continue
                        for locked, other in (pair, pair[::-1]):
                            if set(house.positions(locked)) == set(roof):
                                yield Step.build(
                                    f"In {house.name}, {locked} fits only in two "
                                    f"corners of this rectangle. If the other were "
                                    f"{other}, the rectangle would hold just {both} "
                                    f"and the puzzle would have two solutions.",
                                    eliminate=[(c, other) for c in roof],
                                    cells=corners,
                                    digits=[other],
                                    houses=[house],
                                )


def find_bug(p: Puzzle) -> Iterator[Step]:
    """
    Bivalue Universal Grave + 1. When every empty cell has two candidates and
    every candidate appears twice in each of its houses, the puzzle has two
    solutions. One cell with a third candidate prevents that, so it holds the
    candidate that breaks the pattern.
    """
    if not p.has_unique_solution:
        return
    unsolved = [c for c in p.cells if not c.is_solved]
    odd = [c for c in unsolved if len(c.markup) != 2]
    if len(odd) != 1 or len(odd[0].markup) != 3:
        return
    (cell,) = odd
    for digit in sorted(cell.markup):
        grave = all(
            len(house.positions(d)) - (d == digit and cell in house.cells) in (0, 2)
            for house in p.houses
            for d in DIGITS
        )
        if grave:
            yield Step.build(
                f"Every other empty cell has two candidates. Without {digit} here, "
                f"each candidate would appear twice in every house and the puzzle "
                f"would have two solutions.",
                place=[(cell, digit)],
                cells=[cell],
                digits=[digit],
            )
