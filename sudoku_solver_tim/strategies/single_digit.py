"""Techniques that follow one digit through houses where it has two places."""

from __future__ import annotations

from collections.abc import Iterator
from itertools import combinations

from sudoku_solver_tim.puzzle import DIGITS, Cell, Puzzle
from sudoku_solver_tim.step import Step, name_houses
from sudoku_solver_tim.strategies.base import common_peers


def find_skyscrapers(p: Puzzle) -> Iterator[Step]:
    """
    A digit has two places in each of two rows, and one place of each row is
    in the same column. Those two cannot both hold the digit, so one of the
    two other places does, and a cell that sees both of those does not. The
    same holds with rows and columns swapped.
    """
    for digit in DIGITS:
        for lines, cross in ((p.rows, "column"), (p.columns, "row")):
            pairs = [(line, line.positions(digit)) for line in lines]
            pairs = [(line, cells) for line, cells in pairs if len(cells) == 2]
            for (line1, cells1), (line2, cells2) in combinations(pairs, 2):
                for base1, roof1 in (cells1, cells1[::-1]):
                    for base2, roof2 in (cells2, cells2[::-1]):
                        if getattr(base1, cross) is not getattr(base2, cross):
                            continue
                        if getattr(roof1, cross) is getattr(roof2, cross):
                            continue
                        eliminate = [
                            (c, digit)
                            for c in common_peers(roof1, roof2)
                            if digit in c.markup
                        ]
                        if eliminate:
                            yield Step.build(
                                f"In {name_houses([line1, line2])}, {digit} has two "
                                f"places, and two of them share a {cross}. So one of "
                                f"the two others is {digit}, and a cell that sees "
                                f"both is not.",
                                eliminate=eliminate,
                                cells=[roof1, base1, base2, roof2],
                                digits=[digit],
                                houses=[line1, line2],
                                links=[(roof1, base1), (base1, base2), (base2, roof2)],
                            )


def find_two_string_kites(p: Puzzle) -> Iterator[Step]:
    """
    A digit has two places in a row and two places in a column, and one place
    of each is in the same block. Those two cannot both hold the digit, so one
    of the two far ends does, and the cell that sees both far ends does not.
    """
    for digit in DIGITS:
        rows = [r for r in p.rows if len(r.positions(digit)) == 2]
        columns = [c for c in p.columns if len(c.positions(digit)) == 2]
        for row in rows:
            for column in columns:
                in_row, in_column = row.positions(digit), column.positions(digit)
                if any(c in in_column for c in in_row):
                    continue
                for near_row, far_row in (in_row, in_row[::-1]):
                    for near_column, far_column in (in_column, in_column[::-1]):
                        block = near_row.block
                        if near_column.block is not block:
                            continue
                        if far_row.block is block or far_column.block is block:
                            continue
                        target = p.cell(far_column.row_id, far_row.col_id)
                        if digit in target.markup:
                            yield Step.build(
                                f"{digit} has two places in {row.name} and two in "
                                f"{column.name}, and two of them share {block.name}. "
                                f"So one of the far ends is {digit}, and the cell "
                                f"that sees both is not.",
                                eliminate=[(target, digit)],
                                cells=[far_row, near_row, near_column, far_column],
                                digits=[digit],
                                houses=[row, column, block],
                                links=[
                                    (far_row, near_row),
                                    (near_row, near_column),
                                    (near_column, far_column),
                                ],
                            )


def find_simple_colouring(p: Puzzle) -> Iterator[Step]:
    """
    Link the cells of a digit through houses where it has two places, and give
    linked cells opposite colours. Exactly one colour holds the digit.

    A colour with two cells that see each other is the wrong one. Otherwise a
    cell outside the chain that sees both colours cannot hold the digit.
    """
    for digit in DIGITS:
        links: dict[Cell, list[Cell]] = {}
        for house in p.houses:
            ends = house.positions(digit)
            if len(ends) == 2:
                links.setdefault(ends[0], []).append(ends[1])
                links.setdefault(ends[1], []).append(ends[0])

        coloured: set[Cell] = set()
        for start in links:
            if start in coloured:
                continue
            colour = {start: 0}
            queue = [start]
            consistent = True
            for cell in queue:
                for other in links[cell]:
                    if other not in colour:
                        colour[other] = 1 - colour[cell]
                        queue.append(other)
                    elif colour[other] == colour[cell]:
                        consistent = False
            coloured.update(colour)
            if not consistent or len(colour) < 4:
                continue

            sides = [[c for c in queue if colour[c] == k] for k in (0, 1)]
            drawn = [(a, b) for a in queue for b in links[a] if a.pos < b.pos]
            wrong = next(
                (s for s in sides if any(a.sees(b) for a, b in combinations(s, 2))),
                None,
            )
            if wrong:
                yield Step.build(
                    f"Follow {digit} through the houses where it has two places: "
                    f"the linked cells alternate. Two cells on one side see each "
                    f"other, so that side is not {digit}.",
                    eliminate=[(c, digit) for c in wrong],
                    cells=queue,
                    digits=[digit],
                    links=drawn,
                )
                continue
            eliminate = [
                (c, digit)
                for c in p.cells
                if digit in c.markup
                and c not in colour
                and all(any(c.sees(o) for o in side) for side in sides)
            ]
            if eliminate:
                yield Step.build(
                    f"Follow {digit} through the houses where it has two places: "
                    f"the linked cells alternate, and one side holds {digit}. A "
                    f"cell that sees both sides cannot.",
                    eliminate=eliminate,
                    cells=queue,
                    digits=[digit],
                    links=drawn,
                )
