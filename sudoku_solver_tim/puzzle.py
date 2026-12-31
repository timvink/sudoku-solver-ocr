from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from functools import cached_property
from typing import TYPE_CHECKING

from sudoku_solver_tim.backtracking import Grid, solutions
from sudoku_solver_tim.step import Position, Step

if TYPE_CHECKING:
    from sudoku_solver_tim.strategies import Strategy

DIGITS = range(1, 10)


class SudokuError(ValueError):
    """The grid breaks the rules of sudoku."""


class Cell:
    def __init__(
        self,
        value: int,
        row_id: int,
        col_id: int,
        block: Block | None = None,
        row: Row | None = None,
        column: Column | None = None,
        blockrow: BlockRow | None = None,
        blockcolumn: BlockColumn | None = None,
    ) -> None:
        self.value = value
        self.row_id = row_id
        self.col_id = col_id

        self.block = block or Block(0)
        self.row = row or Row(0)
        self.column = column or Column(0)
        self.blockrow = blockrow or BlockRow(0, [])
        self.blockcolumn = blockcolumn or BlockColumn(0, [])

        self.markup: set[int] = set(DIGITS) if value == 0 else set()

    def __repr__(self) -> str:
        return f"Cell(value={self.value}, row_id={self.row_id}, col_id={self.col_id})"

    @property
    def pos(self) -> Position:
        return (self.row_id, self.col_id)

    @property
    def name(self) -> str:
        return f"r{self.row_id + 1}c{self.col_id + 1}"

    @property
    def is_solved(self) -> bool:
        return self.value != 0

    @property
    def groups(self) -> tuple[Row, Column, Block]:
        return (self.row, self.column, self.block)

    @cached_property
    def peers(self) -> list[Cell]:
        """The 20 other cells in the same row, column or block."""
        seen = {c.pos: c for g in self.groups for c in g.cells if c is not self}
        return [seen[pos] for pos in sorted(seen)]

    def sees(self, other: Cell) -> bool:
        return other is not self and (
            self.row is other.row
            or self.column is other.column
            or self.block is other.block
        )

    def set_solution(self, value: int) -> Cell:
        if value not in DIGITS:
            raise SudokuError(f"A cell holds a digit from 1 to 9, not {value!r}")
        if self.value not in (0, value):
            raise SudokuError(f"{self.name} already holds {self.value}")
        for group in self.groups:
            if any(c.value == value for c in group.cells if c is not self):
                raise SudokuError(f"{value} appears twice in {group.name}")

        self.value = value
        self.markup = set()
        for peer in self.peers:
            peer.remove_markup(value)
        return self

    def remove_markup(self, value: Iterable[int] | int) -> bool:
        """Remove candidates. Returns whether the cell changed."""
        values = [value] if isinstance(value, int) else value
        updated = False
        for v in values:
            if v not in self.markup:
                continue
            if len(self.markup) == 1:
                raise SudokuError(f"No digit fits in {self.name}")
            updated = True
            self.markup.remove(v)
        return updated


class Group:
    """A house: nine cells that must hold the digits 1 to 9."""

    kind = "group"
    label = "group"

    def __init__(self, id: int) -> None:
        self.id = id
        self.cells: list[Cell] = []

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self.id})"

    def __iter__(self) -> Iterator[Cell]:
        return iter(self.cells)

    @property
    def name(self) -> str:
        return f"{self.label} {self.id + 1}"

    @property
    def unsolved(self) -> list[Cell]:
        return [c for c in self.cells if not c.is_solved]

    def positions(self, digit: int) -> list[Cell]:
        """The cells where the digit is still a candidate."""
        return [c for c in self.cells if digit in c.markup]


class Block(Group):
    kind = "block"
    label = "box"


class Row(Group):
    kind = "row"
    label = "row"


class Column(Group):
    kind = "column"
    label = "column"


class BlockRow:
    """Three blocks side by side."""

    line_kind = "row"

    def __init__(self, id: int, blocks: list[Block]) -> None:
        self.id = id
        self.cells: list[Cell] = []
        self.blocks = blocks


class BlockColumn(BlockRow):
    """Three blocks on top of each other."""

    line_kind = "column"


class Puzzle:
    """
    A sudoku puzzle that solves itself one explained step at a time.

    ```python
    from sudoku_solver_tim import Puzzle

    puzzle = Puzzle.from_string(
        "2.48........7.5....13.....9..7.......26....3.3...26.4...9..845.87.....16....6.2.."
    )
    puzzle.solve_step()  # the easiest next move, as a Step
    puzzle.solve()
    ```
    """

    def __init__(self, grid: Sequence[Sequence[int]]) -> None:
        """
        Args:
            grid: 9 rows of 9 digits, with 0 for an empty cell.

        Raises:
            SudokuError: The grid has the wrong shape, or a digit appears twice
                in a row, column or block.
        """
        self._grid = _checked(grid)

        self.strategies_used: set[str] = set()
        self.cells: list[Cell] = []
        self.blocks = [Block(id) for id in range(9)]
        self.rows = [Row(id) for id in range(9)]
        self.columns = [Column(id) for id in range(9)]
        self.houses: list[Group] = [*self.rows, *self.columns, *self.blocks]
        self.blockrows = [BlockRow(i, self.blocks[i * 3 : i * 3 + 3]) for i in range(3)]
        self.blockcolumns = [BlockColumn(i, self.blocks[i::3]) for i in range(3)]

        for row_id, row in enumerate(self._grid):
            for col_id, value in enumerate(row):
                block_id = (row_id // 3) * 3 + (col_id // 3)
                cell = Cell(
                    value=value,
                    row_id=row_id,
                    col_id=col_id,
                    block=self.blocks[block_id],
                    row=self.rows[row_id],
                    column=self.columns[col_id],
                    blockrow=self.blockrows[row_id // 3],
                    blockcolumn=self.blockcolumns[col_id // 3],
                )
                self.cells.append(cell)
                for group in (*cell.groups, cell.blockrow, cell.blockcolumn):
                    group.cells.append(cell)

        for cell in self.cells:
            if cell.value != 0:
                cell.set_solution(cell.value)

    @classmethod
    def from_string(cls, string: str) -> Puzzle:
        """
        Create a puzzle from 81 characters, with `.` or `0` for an empty cell.

        Whitespace is ignored, so the rows can be on separate lines.

        ```python
        Puzzle.from_string(
            "2.48........7.5....13.....9..7.......26....3.3...26.4...9..845.87.....16....6.2.."
        )
        ```
        """
        chars = "".join(string.split())
        if len(chars) != 81 or not set(chars) <= set("0123456789."):
            raise SudokuError(
                "A puzzle string has 81 characters: digits, or . for empty"
            )
        values = [0 if c == "." else int(c) for c in chars]
        return cls([values[i : i + 9] for i in range(0, 81, 9)])

    def to_string(self) -> str:
        return "".join(str(c.value) if c.value else "." for c in self.cells)

    @property
    def grid(self) -> Grid:
        return [[c.value for c in row.cells] for row in self.rows]

    @property
    def candidates(self) -> list[list[list[int]]]:
        return [[sorted(c.markup) for c in row.cells] for row in self.rows]

    def cell(self, row_id: int, col_id: int) -> Cell:
        return self.cells[row_id * 9 + col_id]

    @cached_property
    def _solutions(self) -> list[Grid]:
        return solutions(self._grid, limit=2)

    @property
    def solution(self) -> Grid | None:
        """A solution of the grid the puzzle started with, found by backtracking."""
        return self._solutions[0] if self._solutions else None

    @property
    def has_unique_solution(self) -> bool:
        return len(self._solutions) == 1

    def next_step(self, strategies: Iterable[Strategy] | None = None) -> Step | None:
        """
        Find the easiest next move, without making it.

        Args:
            strategies: The strategies to choose from. Defaults to all of them.
        """
        for strategy in _ordered(strategies):
            if step := next(strategy.find(self), None):
                return step
        return None

    def apply(self, step: Step) -> None:
        for row_id, col_id, digit in step.placements:
            self.cell(row_id, col_id).set_solution(digit)
        for row_id, col_id, digit in step.eliminations:
            self.cell(row_id, col_id).remove_markup(digit)
        self.strategies_used.add(step.technique)

    def solve_step(self, strategies: Iterable[Strategy] | None = None) -> Step | None:
        """Find the easiest next move and make it."""
        if step := self.next_step(strategies):
            self.apply(step)
        return step

    def steps(self, strategies: Iterable[Strategy] | None = None) -> Iterator[Step]:
        """
        Make one move after another, until the puzzle is solved or stuck.

        Raises:
            SudokuError: A move shows that the puzzle has no solution.
        """
        chosen = _ordered(strategies)
        while step := self.solve_step(chosen):
            yield step

    def solve(self, strategies: Iterable[Strategy] | None = None) -> bool:
        """
        Solve the puzzle, always making the easiest move available.

        Args:
            strategies: The strategies to choose from. Defaults to all of them.

        Returns:
            Whether the puzzle is solved. A puzzle is not solved when the
            strategies get stuck, or when it has no solution.
        """
        try:
            for _ in self.steps(strategies):
                pass
            return self.is_solved()
        except SudokuError:
            return False

    def is_solved(self) -> bool:
        if not all(c.is_solved for c in self.cells):
            return False
        self.validate()
        return True

    def validate(self) -> None:
        """Check that every row, column and block holds the digits 1 to 9."""
        for group in self.houses:
            if sorted(c.value for c in group.cells) != list(DIGITS):
                raise SudokuError(f"{group.name} does not hold the digits 1 to 9")

    def __str__(self) -> str:
        lines = ["┏━━━━━━━┯━━━━━━━┯━━━━━━━┓"]
        for row in self.rows:
            if row.id in (3, 6):
                lines.append("┠───────┼───────┼───────┨")
            values = [str(c.value) if c.value else "·" for c in row.cells]
            blocks = [" ".join(values[i : i + 3]) for i in (0, 3, 6)]
            lines.append(f"┃ {' │ '.join(blocks)} ┃")
        lines.append("┗━━━━━━━┷━━━━━━━┷━━━━━━━┛")
        return "\n".join(lines)

    __repr__ = __str__

    def show_markup(self, highlight: int | None = None) -> None:
        """Print the grid with the candidates of every empty cell."""
        from rich import box
        from rich.align import Align
        from rich.console import Console
        from rich.panel import Panel
        from rich.table import Table
        from rich.text import Text

        def show(cell: Cell) -> Panel:
            if cell.is_solved:
                value = Text(str(cell.value), justify="center", style="bold")
                centered = Align(value, align="center", vertical="middle")
                return Panel(centered, height=5, width=9)
            marks = Table.grid()
            for digits in ((1, 2, 3), (4, 5, 6), (7, 8, 9)):
                marks.add_row(*(str(d) if d in cell.markup else " " for d in digits))
            return Panel(
                Align(marks, align="center"),
                width=9,
                style="#FFD700" if highlight in cell.markup else "#b76e79",
            )

        table = Table(show_header=False, show_lines=True, box=box.MINIMAL)
        for blockrow in self.blockrows:
            shown = []
            for block in blockrow.blocks:
                grid = Table.grid()
                for i in (0, 3, 6):
                    grid.add_row(*(show(c) for c in block.cells[i : i + 3]))
                shown.append(grid)
            table.add_row(*shown)
        Console().print(table)


def _checked(grid: Sequence[Sequence[int]]) -> Grid:
    rows = [list(row) for row in grid]
    if len(rows) != 9 or any(len(row) != 9 for row in rows):
        raise SudokuError("A grid has 9 rows of 9 cells")
    for row in rows:
        for value in row:
            if not isinstance(value, int) or not 0 <= value <= 9:
                raise SudokuError(f"A cell holds a digit from 0 to 9, not {value!r}")
    return rows


def _ordered(strategies: Iterable[Strategy] | None) -> list[Strategy]:
    """The chosen strategies, easiest first."""
    from sudoku_solver_tim.strategies import STRATEGIES

    if strategies is None:
        return STRATEGIES
    chosen = list(strategies)
    return [s for s in STRATEGIES if s in chosen]
