from __future__ import annotations

from collections.abc import Iterator
from itertools import combinations

from sudoku_solver_tim.puzzle import Puzzle
from sudoku_solver_tim.step import Step, join
from sudoku_solver_tim.strategies.base import common_peers


def find_xy_wings(p: Puzzle) -> Iterator[Step]:
    """
    A pivot cell with candidates XY sees a cell with XZ and a cell with YZ.
    Whatever the pivot holds, one of the two others is Z, so a cell that sees
    both of them is not Z. Also known as a Y-Wing.
    """
    for pivot in p.cells:
        if len(pivot.markup) != 2:
            continue
        wings = [
            c
            for c in pivot.peers
            if len(c.markup) == 2 and len(c.markup & pivot.markup) == 1
        ]
        for a, b in combinations(wings, 2):
            if a.markup & pivot.markup == b.markup & pivot.markup:
                continue
            shared = (a.markup & b.markup) - pivot.markup
            if not shared:
                continue
            (z,) = shared
            eliminate = [(c, z) for c in common_peers(a, b) if z in c.markup]
            if eliminate:
                yield Step.build(
                    f"Whichever of {join(sorted(pivot.markup))} goes in the middle "
                    f"cell, one of the two cells linked to it becomes {z}, so a cell "
                    f"that sees both is not {z}.",
                    eliminate=eliminate,
                    cells=[pivot, a, b],
                    digits=[z],
                    links=[(pivot, a), (pivot, b)],
                )


def find_xyz_wings(p: Puzzle) -> Iterator[Step]:
    """
    A pivot cell with candidates XYZ sees a cell with XZ and a cell with YZ.
    One of the three is Z, so a cell that sees all three is not Z.
    """
    for pivot in p.cells:
        if len(pivot.markup) != 3:
            continue
        wings = [
            c for c in pivot.peers if len(c.markup) == 2 and c.markup < pivot.markup
        ]
        for a, b in combinations(wings, 2):
            if a.markup == b.markup:
                continue
            (z,) = a.markup & b.markup
            eliminate = [(c, z) for c in common_peers(pivot, a, b) if z in c.markup]
            if eliminate:
                yield Step.build(
                    f"One of these three cells is {z}, whatever the middle cell "
                    f"holds, so a cell that sees all three is not {z}.",
                    eliminate=eliminate,
                    cells=[pivot, a, b],
                    digits=[z],
                    links=[(pivot, a), (pivot, b)],
                )


def find_w_wings(p: Puzzle) -> Iterator[Step]:
    """
    Two cells with the same two candidates XY do not see each other, but each
    sees one end of a house where X has two places. They cannot both be X, so
    one of them is Y, and a cell that sees both is not Y.
    """
    bivalue = [c for c in p.cells if len(c.markup) == 2]
    for a, b in combinations(bivalue, 2):
        if a.markup != b.markup or a.sees(b):
            continue
        for x in sorted(a.markup):
            (y,) = a.markup - {x}
            eliminate = [(c, y) for c in common_peers(a, b) if y in c.markup]
            if not eliminate:
                continue
            for house in p.houses:
                ends = house.positions(x)
                if len(ends) != 2 or a in ends or b in ends:
                    continue
                for end_a, end_b in (ends, ends[::-1]):
                    if end_a.sees(a) and end_b.sees(b):
                        yield Step.build(
                            f"In {house.name}, {x} has two places, and each sees "
                            f"one of the two cells with {join(sorted(a.markup))}. "
                            f"Those cannot both be {x}, so one is {y} and a cell "
                            f"that sees both is not {y}.",
                            eliminate=eliminate,
                            cells=[a, b, end_a, end_b],
                            digits=[y],
                            houses=[house],
                            links=[(a, end_a), (end_a, end_b), (end_b, b)],
                        )
                        break
