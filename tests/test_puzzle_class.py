import json

import pytest

from sudoku_solver_tim import Puzzle, Step, SudokuError


def test_puzzle_class():
    # Example from https://www.sudokuoftheday.com/techniques/swordfish
    grid = [
        [1, 9, 5, 3, 6, 7, 2, 4, 8],
        [0, 7, 8, 0, 5, 0, 3, 6, 9],
        [3, 0, 6, 0, 9, 8, 1, 5, 7],
        [0, 0, 3, 7, 8, 0, 5, 9, 0],
        [7, 0, 9, 0, 0, 5, 0, 0, 6],
        [5, 8, 4, 9, 0, 6, 7, 1, 0],
        [8, 3, 2, 5, 4, 9, 6, 7, 1],
        [9, 0, 7, 0, 1, 3, 0, 2, 5],
        [0, 5, 1, 0, 7, 2, 9, 0, 0],
    ]
    p = Puzzle(grid)

    assert len(p.cells) == 9 * 9
    assert len(p.rows) == 9
    assert len(p.columns) == 9
    assert len(p.blocks) == 9
    assert len(p.blockrows) == 3
    assert len(p.blockcolumns) == 3
    for row in p.rows:
        assert len(row.cells) == 9
    for column in p.columns:
        assert len(column.cells) == 9

    assert p.grid == grid


def test_puzzle_from_string():
    string = "2.48........7.5....13.....9..7.......26....3.3...26.4...9..845.87.....16....6.2.."
    grid = [
        [2, 0, 4, 8, 0, 0, 0, 0, 0],
        [0, 0, 0, 7, 0, 5, 0, 0, 0],
        [0, 1, 3, 0, 0, 0, 0, 0, 9],
        [0, 0, 7, 0, 0, 0, 0, 0, 0],
        [0, 2, 6, 0, 0, 0, 0, 3, 0],
        [3, 0, 0, 0, 2, 6, 0, 4, 0],
        [0, 0, 9, 0, 0, 8, 4, 5, 0],
        [8, 7, 0, 0, 0, 0, 0, 1, 6],
        [0, 0, 0, 0, 6, 0, 2, 0, 0],
    ]
    puzzle = Puzzle.from_string(string)
    assert puzzle.grid == grid


STRING = (
    "2.48........7.5....13.....9..7.......26....3.3...26.4...9..845.87.....16....6.2.."
)


def test_puzzle_string_round_trip():
    rows = "\n".join(STRING[i : i + 9] for i in range(0, 81, 9))
    assert Puzzle.from_string(rows).to_string() == STRING
    assert Puzzle.from_string(STRING.replace(".", "0")).to_string() == STRING


@pytest.mark.parametrize("string", ["", STRING[:-1], STRING + "1", "x" + STRING[1:]])
def test_puzzle_from_bad_string(string):
    with pytest.raises(SudokuError):
        Puzzle.from_string(string)


def test_puzzle_rejects_a_bad_grid():
    with pytest.raises(SudokuError, match="9 rows"):
        Puzzle([[0] * 9] * 8)
    with pytest.raises(SudokuError, match="digit from 0 to 9"):
        Puzzle([[10] + [0] * 8] + [[0] * 9] * 8)
    with pytest.raises(SudokuError, match="5 appears twice in row 1"):
        Puzzle([[5, 0, 0, 0, 0, 0, 0, 0, 5]] + [[0] * 9] * 8)
    with pytest.raises(SudokuError, match="No digit fits in r1c9"):
        Puzzle([[1, 2, 3, 4, 5, 6, 7, 8, 0], [0] * 8 + [9]] + [[0] * 9] * 7)


def test_puzzle_does_not_change_the_grid_it_was_given():
    grid = [[0] * 9 for _ in range(9)]
    puzzle = Puzzle(grid)
    grid[0][0] = 5
    assert puzzle.grid[0][0] == 0
    assert puzzle.solution is not None and not puzzle.has_unique_solution


def test_puzzle_solution():
    puzzle = Puzzle.from_string(STRING)
    assert puzzle.has_unique_solution
    assert puzzle.solution is not None
    assert puzzle.solve()
    assert puzzle.grid == puzzle.solution


def test_puzzle_without_a_solution():
    """The two empty cells of row 1 both need a 9."""
    rows = ["1234567.."] + ["........."] * 8
    rows[3] = ".......8."
    rows[6] = "........8"
    puzzle = Puzzle.from_string("".join(rows))

    assert puzzle.solution is None
    assert not puzzle.has_unique_solution
    assert not puzzle.solve()
    with pytest.raises(SudokuError, match="No digit fits"):
        list(Puzzle.from_string(puzzle.to_string()).steps())


def test_a_placed_digit_cannot_be_replaced():
    puzzle = Puzzle([[0] * 9 for _ in range(9)])
    puzzle.cell(0, 0).set_solution(1)
    puzzle.cell(0, 0).set_solution(1)

    with pytest.raises(SudokuError, match="r1c1 already holds 1"):
        puzzle.cell(0, 0).set_solution(2)
    with pytest.raises(SudokuError, match="from 1 to 9"):
        puzzle.cell(0, 1).set_solution(10)


def test_puzzle_as_text():
    text = str(Puzzle.from_string(STRING))
    assert text.splitlines()[1] == "┃ 2 · 4 │ 8 · · │ · · · ┃"
    assert len(text.splitlines()) == 13


def test_next_step_explains_without_changing_the_puzzle():
    puzzle = Puzzle.from_string(STRING)

    step = puzzle.next_step()

    assert isinstance(step, Step)
    assert step.technique == "Single Candidate"
    ((row, column, digit),) = step.placements
    assert puzzle.solution is not None and puzzle.solution[row][column] == digit
    assert puzzle.to_string() == STRING
    assert json.loads(json.dumps(step.to_dict()))["placements"] == [
        [row, column, digit]
    ]
    assert str(step).startswith("Single Candidate: ")


def test_solve_step_makes_one_move():
    puzzle = Puzzle.from_string(STRING)

    step = puzzle.solve_step()

    assert step is not None
    assert sum(a != b for a, b in zip(puzzle.to_string(), STRING)) == 1
    assert puzzle.strategies_used == {step.technique}


def test_steps_lead_to_the_solution():
    puzzle = Puzzle.from_string(STRING)

    steps = list(puzzle.steps())

    assert puzzle.is_solved()
    assert sum(len(step.placements) for step in steps) == STRING.count(".")
    assert puzzle.solve_step() is None
