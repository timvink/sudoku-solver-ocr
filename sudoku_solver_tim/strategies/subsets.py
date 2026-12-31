from __future__ import annotations

from collections.abc import Iterator
from itertools import combinations

from sudoku_solver_tim.puzzle import DIGITS, Puzzle
from sudoku_solver_tim.step import Step, join

_COUNT = {2: "Two", 3: "Three", 4: "Four"}


def find_naked_subsets(p: Puzzle, size: int) -> Iterator[Step]:
    """
    `size` cells of a house that hold `size` digits between them keep those
    digits for themselves.

    See https://www.sudokuoftheday.com/techniques/naked-pairs-triples
    """
    for group in p.houses:
        cells = [c for c in group.unsolved if 2 <= len(c.markup) <= size]
        for subset in combinations(cells, size):
            digits = set().union(*(c.markup for c in subset))
            if len(digits) != size:
                continue
            # A pair in one row can also sit in one block, and then clears both.
            shared = [group] + [
                g
                for g in subset[0].groups
                if g is not group and all(c in g.cells for c in subset)
            ]
            eliminate = [
                (c, d)
                for g in shared
                for c in g.unsolved
                if c not in subset
                for d in digits & c.markup
            ]
            if eliminate:
                yield Step.build(
                    f"{_COUNT[size]} cells in {group.name} hold only "
                    f"{join(sorted(digits))}, so no other cell there can.",
                    eliminate=eliminate,
                    cells=subset,
                    digits=digits,
                    houses=shared,
                )


def find_hidden_subsets(p: Puzzle, size: int) -> Iterator[Step]:
    """
    `size` digits of a house that fit in the same `size` cells leave no room
    for other digits in those cells.

    See https://www.sudokuoftheday.com/techniques/hidden-pairs-triples
    """
    for group in p.houses:
        places = {d: group.positions(d) for d in DIGITS}
        for digits in combinations([d for d in DIGITS if places[d]], size):
            cells = list({c.pos: c for d in digits for c in places[d]}.values())
            if len(cells) != size:
                continue
            eliminate = [(c, d) for c in cells for d in c.markup - set(digits)]
            if eliminate:
                yield Step.build(
                    f"In {group.name}, {join(digits)} fit only in these "
                    f"{_COUNT[size].lower()} cells, so those cells hold nothing else.",
                    eliminate=eliminate,
                    cells=cells,
                    digits=digits,
                    houses=[group],
                )
