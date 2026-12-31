"""Judge a scanned grid and list the moves that solve it."""

from __future__ import annotations

from sudoku_solver_tim import Puzzle, SudokuError
from sudoku_solver_tim.backtracking import Grid, solutions
from sudoku_solver_tim.strategies import STRATEGIES, STRATEGY_NAMES, brute_force


def analyse(given: str, filled: str) -> dict:
    """
    Check the digits of a puzzle and find the moves that solve it.

    Args:
        given: The digits printed as part of the puzzle: 81 characters, with
            `.` for an empty cell.
        filled: The digits that the solver wrote in, in the same form.

    Returns:
        A dictionary with:

        - `status`: `ok`, or `solved` when no cell is empty, or
          `mistakes` when digits of the solver are wrong, or
          `conflict` when a digit appears twice in a house, or
          `unsolvable` when no solution exists, or
          `ambiguous` when more than one solution exists.
        - `conflicts`: the cells with a digit that appears twice in a house.
        - `mistakes`: the wrong digits of the solver, as row, column and the
          right digit.
        - `steps`: the moves from the grid, without the mistakes, to the
          solution. Without uniqueness techniques and guesses when the puzzle
          is ambiguous.
        - `solution`: the solution as 81 digits, when there is exactly one.
    """
    givens = _grid(given)
    grid = [
        [g or f for g, f in zip(given_row, filled_row, strict=True)]
        for given_row, filled_row in zip(givens, _grid(filled), strict=True)
    ]
    result: dict = {
        "given": given,
        "filled": "".join(
            "." if g or not v else str(v)
            for given_row, row in zip(givens, grid, strict=True)
            for g, v in zip(given_row, row, strict=True)
        ),
        "status": "ok",
        "conflicts": _conflicts(grid),
        "mistakes": [],
        "steps": [],
        "solution": None,
    }

    found = [] if result["conflicts"] else solutions(grid)
    if not found:
        from_givens = solutions(givens)
        if grid == givens or len(from_givens) != 1:
            result["status"] = "conflict" if result["conflicts"] else "unsolvable"
            return result
        # The printed digits have one solution, so the solver went wrong.
        solution = from_givens[0]
        result["status"] = "mistakes"
        result["mistakes"] = [
            [r, c, solution[r][c]]
            for r in range(9)
            for c in range(9)
            if grid[r][c] and grid[r][c] != solution[r][c]
        ]
        for r, c, _ in result["mistakes"]:
            grid[r][c] = 0
        found = from_givens

    if len(found) == 1:
        result["solution"] = "".join(str(v) for row in found[0] for v in row)
        strategies = STRATEGIES
    else:
        result["status"] = "ambiguous"
        strategies = [s for s in STRATEGIES if s is not brute_force]

    try:
        result["steps"] = [
            {**step.to_dict(), "level": STRATEGY_NAMES[step.technique].level}
            for step in Puzzle(grid).steps(strategies)
        ]
    except SudokuError:
        result["status"] = "unsolvable"
        return result

    if result["status"] == "ok" and not result["steps"]:
        result["status"] = "solved"
    return result


def _grid(string: str) -> Grid:
    return [
        [0 if c == "." else int(c) for c in string[i : i + 9]] for i in range(0, 81, 9)
    ]


def _conflicts(grid: Grid) -> list[list[int]]:
    """The cells that hold a digit which appears twice in a row, column or block."""
    houses = (
        [[(r, c) for c in range(9)] for r in range(9)]
        + [[(r, c) for r in range(9)] for c in range(9)]
        + [
            [(br + r, bc + c) for r in range(3) for c in range(3)]
            for br in (0, 3, 6)
            for bc in (0, 3, 6)
        ]
    )
    clashing = set()
    for house in houses:
        for r, c in house:
            same = [(r2, c2) for r2, c2 in house if grid[r2][c2] == grid[r][c]]
            if grid[r][c] and len(same) > 1:
                clashing.add((r, c))
    return [list(cell) for cell in sorted(clashing)]
