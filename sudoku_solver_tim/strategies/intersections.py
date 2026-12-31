from __future__ import annotations

from collections.abc import Iterator
from itertools import combinations

from sudoku_solver_tim.puzzle import DIGITS, Cell, Puzzle
from sudoku_solver_tim.step import Step, name_houses


def find_candidate_lines(p: Puzzle) -> Iterator[Step]:
    """
    A digit that fits in one line of a block cannot be elsewhere in that line.

    See https://www.sudokuoftheday.com/techniques/candidate-lines
    """
    for block in p.blocks:
        for digit in DIGITS:
            cells = block.positions(digit)
            if not cells:
                continue
            for line in (cells[0].row, cells[0].column):
                if any(c not in line.cells for c in cells):
                    continue
                others = [c for c in line.positions(digit) if c not in cells]
                if others:
                    yield Step.build(
                        f"In {block.name}, {digit} must be in {line.name}, "
                        f"so it cannot be elsewhere in that {line.label}.",
                        eliminate=[(c, digit) for c in others],
                        cells=cells,
                        digits=[digit],
                        houses=[block, line],
                    )


def find_line_pairs(p: Puzzle, pairs_only: bool) -> Iterator[Step]:
    """
    Two blocks that limit a digit to the same two lines keep it out of those
    lines in the third block.

    With `pairs_only` the digit has two places in each of the two blocks. That
    is Double Pairs, otherwise it is Multiple Lines. See
    https://www.sudokuoftheday.com/techniques/double-pairs and
    https://www.sudokuoftheday.com/techniques/multiple-lines
    """
    for digit in DIGITS:
        for band in (*p.blockrows, *p.blockcolumns):
            by_row = band.line_kind == "row"
            lines_of = p.rows if by_row else p.columns

            for block1, block2 in combinations(band.blocks, 2):
                cells1, cells2 = block1.positions(digit), block2.positions(digit)
                if not cells1 or not cells2:
                    continue
                if pairs_only and (len(cells1), len(cells2)) != (2, 2):
                    continue
                lines = _line_ids(cells1, by_row)
                if len(lines) != 2 or lines != _line_ids(cells2, by_row):
                    continue
                (third,) = (b for b in band.blocks if b not in (block1, block2))
                others = [
                    c for c in third.positions(digit) if _line_ids([c], by_row) <= lines
                ]
                if others:
                    houses = [lines_of[i] for i in sorted(lines)]
                    yield Step.build(
                        f"In {name_houses([block1, block2])}, {digit} fits only in "
                        f"{name_houses(houses)}, so in {third.name} it must be in "
                        f"the other {band.line_kind}.",
                        eliminate=[(c, digit) for c in others],
                        cells=[*cells1, *cells2],
                        digits=[digit],
                        houses=[block1, block2, third],
                    )


def _line_ids(cells: list[Cell], by_row: bool) -> set[int]:
    return {c.row_id if by_row else c.col_id for c in cells}
