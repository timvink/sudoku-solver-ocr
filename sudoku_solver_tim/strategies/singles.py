from __future__ import annotations

from collections.abc import Iterator

from sudoku_solver_tim.puzzle import DIGITS, Puzzle
from sudoku_solver_tim.step import Step


def find_single_candidates(p: Puzzle) -> Iterator[Step]:
    """
    A cell with one candidate left holds that digit.

    See https://www.sudokuoftheday.com/techniques/single-candidate
    """
    steps = []
    for cell in p.cells:
        if len(cell.markup) != 1:
            continue
        (digit,) = cell.markup
        full_house = next((g for g in cell.groups if len(g.unsolved) == 1), None)
        if full_house:
            reason = f"{digit} is the last digit missing from {full_house.name}."
            houses = [full_house]
        elif {peer.value for peer in cell.peers} >= set(DIGITS) - {digit}:
            reason = f"Its row, column and box already hold every digit except {digit}."
            houses = list(cell.groups)
        else:
            reason = f"{digit} is the only candidate left in this cell."
            houses = []
        step = Step.build(
            reason, place=[(cell, digit)], cells=[cell], digits=[digit], houses=houses
        )
        steps.append((full_house is None, step))
    # The last empty cell of a house is the easiest single to see.
    yield from (step for _, step in sorted(steps, key=lambda item: item[0]))


def find_single_positions(p: Puzzle) -> Iterator[Step]:
    """
    A digit with one place left in a row, column or block goes there.

    See https://www.sudokuoftheday.com/techniques/single-position
    """
    for group in (*p.blocks, *p.rows, *p.columns):
        for digit in DIGITS:
            cells = group.positions(digit)
            if len(cells) == 1:
                yield Step.build(
                    f"In {group.name}, {digit} fits in only one cell.",
                    place=[(cells[0], digit)],
                    cells=cells,
                    digits=[digit],
                    houses=[group],
                )
