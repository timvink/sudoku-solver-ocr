import json
from pathlib import Path

from sudoku_solver_tim.puzzle import Cell, Group, Puzzle
from sudoku_solver_tim.strategies import Strategy

FIXTURES = Path(__file__).parent / "fixtures"

SITE_EXAMPLES = [
    example
    for path in sorted(FIXTURES.glob("*.json"))
    for example in json.loads(path.read_text())
]
"""Puzzles of sudokuoftheday.com, with the techniques the site says they need."""

GRIDS = (FIXTURES / "grids.txt").read_text().split()


def empty_puzzle(unique: bool = False) -> Puzzle:
    """
    A puzzle without digits, to set values and candidates on by hand.

    Args:
        unique: Pretend the puzzle has one solution, which the uniqueness
            techniques need.
    """
    puzzle = Puzzle([[0] * 9 for _ in range(9)])
    if unique:
        puzzle.__dict__["_solutions"] = [puzzle.grid]
    return puzzle


def set_candidates(puzzle: Puzzle, candidates: dict[tuple[int, int], set[int]]) -> None:
    for (row, column), digits in candidates.items():
        puzzle.cell(row, column).markup = set(digits)


def confine(puzzle: Puzzle, digit: int, house: Group, keep: list[int]) -> None:
    """Leave the digit as a candidate only in the cells of the house at `keep`."""
    for index, cell in enumerate(house.cells):
        if index not in keep:
            cell.markup.discard(digit)


def cells_with(puzzle: Puzzle, digit: int) -> set[tuple[int, int]]:
    return {cell.pos for cell in puzzle.cells if digit in cell.markup}


def changed_cells(strategy: Strategy, puzzle: Puzzle) -> list[Cell]:
    """Apply the strategy and return the cells of the first row that changed."""
    row = puzzle.rows[0]
    before = [set(cell.markup) for cell in row.cells]
    strategy(puzzle)
    return [cell for cell, old in zip(row.cells, before) if cell.markup != old]
