from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from itertools import pairwise

from sudoku_solver_tim.puzzle import Cell, Puzzle
from sudoku_solver_tim.step import Step
from sudoku_solver_tim.strategies.base import common_peers

_HOUSES = (
    [[r * 9 + c for c in range(9)] for r in range(9)]
    + [[r * 9 + c for r in range(9)] for c in range(9)]
    + [
        [(br + r) * 9 + bc + c for r in range(3) for c in range(3)]
        for br in (0, 3, 6)
        for bc in (0, 3, 6)
    ]
)
_PEERS = [
    sorted({j for house in _HOUSES if i in house for j in house} - {i})
    for i in range(81)
]


def find_xy_chains(p: Puzzle, max_length: int = 8) -> Iterator[Step]:
    """
    A chain of cells with two candidates each, where every cell sees the next
    and shares a candidate with it. If the first cell is not Z, each cell in
    turn is forced, and the last becomes Z. So one end is Z, and a cell that
    sees both ends is not.
    """
    for start in p.cells:
        if len(start.markup) != 2:
            continue
        for z in sorted(start.markup):
            (first,) = start.markup - {z}
            queue: deque[tuple[Cell, int, tuple[Cell, ...]]] = deque()
            queue.append((start, first, (start,)))
            visited = {(start, first)}
            while queue:
                cell, value, path = queue.popleft()
                if value == z and len(path) >= 3:
                    eliminate = [
                        (c, z)
                        for c in common_peers(start, cell)
                        if z in c.markup and c not in path
                    ]
                    if eliminate:
                        yield Step.build(
                            f"If the first cell of this chain is not {z}, each "
                            f"cell forces the next and the last becomes {z}. So "
                            f"one end is {z}, and a cell that sees both is not.",
                            eliminate=eliminate,
                            cells=path,
                            digits=[z],
                            links=pairwise(path),
                        )
                        break
                if len(path) == max_length:
                    continue
                for nxt in cell.peers:
                    if len(nxt.markup) != 2 or value not in nxt.markup or nxt in path:
                        continue
                    (forced,) = nxt.markup - {value}
                    if (nxt, forced) not in visited:
                        visited.add((nxt, forced))
                        queue.append((nxt, forced, path + (nxt,)))


def _follow(masks: list[int], values: list[int], index: int, digit: int) -> bool:
    """
    Place a digit and every single that follows from it.

    `masks` holds the candidates of each cell as bits, `values` the digits
    placed. Both change. Returns False when a cell or a digit runs out of places.
    """
    queue = [(index, digit)]
    while True:
        while queue:
            i, d = queue.pop()
            if values[i] == d:
                continue
            bit = 1 << d
            if values[i] or not masks[i] & bit:
                return False
            values[i], masks[i] = d, 0
            for j in _PEERS[i]:
                if masks[j] & bit:
                    masks[j] ^= bit
                    if not masks[j]:
                        return False
                    if masks[j] & (masks[j] - 1) == 0:
                        queue.append((j, masks[j].bit_length() - 1))
        for house in _HOUSES:
            placed = {values[i] for i in house}
            for d in range(1, 10):
                if d in placed:
                    continue
                places = [i for i in house if masks[i] >> d & 1]
                if not places:
                    return False
                if len(places) == 1:
                    queue.append((places[0], d))
        if not queue:
            return True


def find_forcing_chains(p: Puzzle) -> Iterator[Step]:
    """
    Try each candidate of a cell and follow the singles that result.

    A candidate that leaves some cell or digit without a place is wrong. And a
    cell that gets the same digit whichever candidate is tried holds that digit.

    See https://www.sudokuoftheday.com/techniques/forcing-chains
    """
    masks = [sum(1 << d for d in c.markup) for c in p.cells]
    values = [c.value for c in p.cells]
    unsolved = [c for c in p.cells if not c.is_solved]
    for cell in sorted(unsolved, key=lambda c: len(c.markup)):
        index = cell.row_id * 9 + cell.col_id
        outcomes = {}
        for digit in sorted(cell.markup):
            trial_masks, trial_values = masks.copy(), values.copy()
            if _follow(trial_masks, trial_values, index, digit):
                outcomes[digit] = trial_values
            else:
                outcomes[digit] = None

        dead = [d for d, outcome in outcomes.items() if outcome is None]
        if len(dead) == len(outcomes):
            continue
        if dead:
            digit = dead[0]
            yield Step.build(
                f"If this cell were {digit}, the singles that follow leave a "
                f"cell or a digit without a place. So it is not {digit}.",
                eliminate=[(cell, digit)],
                cells=[cell],
                digits=[digit],
            )
            continue

        grids = list(outcomes.values())
        for other in unsolved:
            i = other.row_id * 9 + other.col_id
            digit = grids[0][i]
            if other is cell or not digit or any(g[i] != digit for g in grids):
                continue
            yield Step.build(
                f"Whichever candidate goes in the marked cell, the singles that "
                f"follow put {digit} here.",
                place=[(other, digit)],
                cells=[cell, other],
                digits=[digit],
                links=[(cell, other)],
            )
            break
