import pytest

from sudoku_solver_tim.puzzle import Puzzle
from sudoku_solver_tim.strategies import STRATEGY_NAMES
from tests.helpers import SITE_EXAMPLES

# Up to this level the site lists exactly the techniques a puzzle needs. Above
# it, the site lists techniques that this solver can do without.
EXACT_LEVELS = {"beginner", "easy", "medium"}


@pytest.mark.parametrize(
    "example", SITE_EXAMPLES, ids=lambda e: e["url"].split("dailypuzzles/")[-1]
)
def test_solves_with_the_techniques_the_site_lists(example):
    level = example["url"].rsplit("/", 1)[-1]
    names = set(example["strategies"])

    p = Puzzle(example["puzzle"])
    assert p.solve(strategies=[STRATEGY_NAMES[name] for name in names])

    if level in EXACT_LEVELS:
        assert p.strategies_used == names
    else:
        assert p.strategies_used <= names
