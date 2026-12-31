"""
Time how long the fixture puzzles take to solve, with all strategies and with
brute force only.

```
uv run scripts/benchmark.py
```
"""

import json
import time
from pathlib import Path
from statistics import median

from sudoku_solver_tim import Puzzle
from sudoku_solver_tim.strategies import brute_force

FIXTURES = Path(__file__).parent.parent / "tests" / "fixtures"


def read_puzzles() -> dict[str, list[str]]:
    """Puzzles as strings, by the level of difficulty the site gives them."""
    puzzles: dict[str, list[str]] = {}
    for path in sorted(FIXTURES.glob("*.json")):
        for example in json.loads(path.read_text()):
            level = example["url"].rsplit("/", 1)[-1]
            puzzles.setdefault(level, []).append(Puzzle(example["puzzle"]).to_string())
    puzzles["grids.txt"] = (FIXTURES / "grids.txt").read_text().split()[::10]
    return puzzles


def time_solving(strings: list[str], strategies=None) -> list[float]:
    """Milliseconds to solve each puzzle."""
    timings = []
    for string in strings:
        puzzle = Puzzle.from_string(string)
        start = time.perf_counter()
        puzzle.solve(strategies)
        timings.append((time.perf_counter() - start) * 1000)
    return timings


def main() -> None:
    print(
        f"{'level':<12}{'puzzles':>8}{'all: median':>14}{'max':>9}{'brute: median':>16}{'max':>9}"
    )
    for level, strings in read_puzzles().items():
        logic = time_solving(strings)
        brute = time_solving(strings, [brute_force])
        print(
            f"{level:<12}{len(strings):>8}{median(logic):>11.1f} ms{max(logic):>6.0f} ms"
            f"{median(brute):>13.1f} ms{max(brute):>6.0f} ms"
        )


if __name__ == "__main__":
    main()
