"""Backtracking search: finds solutions without explaining them."""

from __future__ import annotations

Grid = list[list[int]]

_ALL = 0b1111111110
_BOX = [(r // 3) * 3 + c // 3 for r in range(9) for c in range(9)]


def solutions(
    grid: Grid, limit: int = 2, allowed: list[int] | None = None
) -> list[Grid]:
    """
    Return up to `limit` solutions of the grid, which uses 0 for an empty cell.

    A limit of 2 is enough to tell whether a puzzle has no solution, exactly
    one, or more than one.

    Args:
        grid: 9 rows of 9 digits.
        limit: Stop searching after this many solutions.
        allowed: For each of the 81 cells, the digits it may hold when it
            is empty, as bits: bit 5 set means 5 is allowed. Defaults to
            every digit.
    """
    if limit <= 0:
        return []
    rows, cols, boxes = [0] * 9, [0] * 9, [0] * 9
    board = [value for row in grid for value in row]
    for i, value in enumerate(board):
        if value:
            bit = 1 << value
            r, c, b = i // 9, i % 9, _BOX[i]
            if (rows[r] | cols[c] | boxes[b]) & bit:
                return []
            rows[r] |= bit
            cols[c] |= bit
            boxes[b] |= bit

    empty = [i for i, value in enumerate(board) if not value]
    found: list[Grid] = []

    def search() -> bool:
        """Return True when enough solutions are found."""
        best, best_options, best_count = -1, 0, 10
        for index, i in enumerate(empty):
            if board[i]:
                continue
            options = _ALL & ~(rows[i // 9] | cols[i % 9] | boxes[_BOX[i]])
            if allowed is not None:
                options &= allowed[i]
            count = options.bit_count()
            if count < best_count:
                best, best_options, best_count = index, options, count
                if count <= 1:
                    break
        if best < 0:
            found.append([board[r * 9 : r * 9 + 9] for r in range(9)])
            return len(found) >= limit

        i = empty[best]
        r, c, b = i // 9, i % 9, _BOX[i]
        while best_options:
            bit = best_options & -best_options
            best_options ^= bit
            board[i] = bit.bit_length() - 1
            rows[r] |= bit
            cols[c] |= bit
            boxes[b] |= bit
            done = search()
            rows[r] ^= bit
            cols[c] ^= bit
            boxes[b] ^= bit
            board[i] = 0
            if done:
                return True
        return False

    search()
    return found
