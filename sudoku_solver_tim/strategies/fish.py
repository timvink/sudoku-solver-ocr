from __future__ import annotations

from collections.abc import Iterator
from itertools import combinations

from sudoku_solver_tim.puzzle import DIGITS, Puzzle
from sudoku_solver_tim.step import Step, name_houses


def find_fish(p: Puzzle, size: int) -> Iterator[Step]:
    """
    When a digit in `size` rows fits only in the same `size` columns, it takes
    one cell of each of those columns, so it leaves their other cells. The same
    holds with rows and columns swapped.

    Size 2 is an X-Wing, 3 a Swordfish and 4 a Jellyfish. See
    https://www.sudokuoftheday.com/techniques/x-wings and
    https://www.sudokuoftheday.com/techniques/swordfish
    """
    for digit in DIGITS:
        for base, cover in ((p.rows, p.columns), (p.columns, p.rows)):
            candidates = [(line, line.positions(digit)) for line in base]
            candidates = [
                (line, cells) for line, cells in candidates if 2 <= len(cells) <= size
            ]
            for chosen in combinations(candidates, size):
                fish = [c for _, cells in chosen for c in cells]
                cover_lines = [
                    line for line in cover if any(c in line.cells for c in fish)
                ]
                if len(cover_lines) != size:
                    continue
                others = [
                    c
                    for line in cover_lines
                    for c in line.positions(digit)
                    if c not in fish
                ]
                if others:
                    base_lines = [line for line, _ in chosen]
                    yield Step.build(
                        f"In {name_houses(base_lines)}, {digit} fits only in "
                        f"{name_houses(cover_lines)}, so it leaves the other cells "
                        f"of those {cover_lines[0].label}s.",
                        eliminate=[(c, digit) for c in others],
                        cells=fish,
                        digits=[digit],
                        houses=[*base_lines, *cover_lines],
                    )
