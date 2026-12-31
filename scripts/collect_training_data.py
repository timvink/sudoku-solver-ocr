"""
Collect the daily puzzles of sudokuoftheday.com as test fixtures, with the
techniques the site says each puzzle needs.

```
uv run scripts/collect_training_data.py [--date YYYY-MM-DD]
```
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.sudokuoftheday.com/dailypuzzles/"
LEVELS = ["beginner", "easy", "medium", "tricky", "fiendish", "diabolical"]
FIXTURES = Path(__file__).parent.parent / "tests" / "fixtures"
TIMEOUT = 30


def fetch_sudoku_details(url: str) -> dict:
    page = requests.get(url, timeout=TIMEOUT)
    page.raise_for_status()
    soup = BeautifulSoup(page.content, "html.parser")

    image = soup.find("img", class_="puzzle")
    if image is None:
        raise ValueError(f"No puzzle image on {url}")
    svg = requests.get(urljoin(url, str(image["src"])), timeout=TIMEOUT)
    svg.raise_for_status()

    techniques = soup.find("div", class_="techniquelist")
    if techniques is None:
        raise ValueError(f"No list of techniques on {url}")
    strategies = [a.get_text().strip() for a in techniques.find_all("a")]

    return {"url": url, "strategies": strategies, "puzzle": parse_sudoku_svg(svg.text)}


def parse_sudoku_svg(svg: str) -> list[list[int]]:
    """Read the digits from the image: cells are 111 wide, after a border of 8."""
    board = [[0] * 9 for _ in range(9)]
    for text in ElementTree.fromstring(svg).iter("{http://www.w3.org/2000/svg}text"):
        value = (text.text or "").strip()
        column = int((float(text.attrib["x"]) - 8) / 111)
        row = int((float(text.attrib["y"]) - 8) / 111)
        if value.isdigit() and 0 <= row < 9 and 0 <= column < 9:
            board[row][column] = int(value)
    if not any(any(row) for row in board):
        raise ValueError("No digits in the puzzle image")
    return board


def to_json(examples: list[dict]) -> str:
    """Indented JSON, with each row of a puzzle on one line."""
    text = json.dumps(examples, indent=4)
    return re.sub(
        r"\[\s+((?:\d,\s+){8}\d)\s+\]",
        lambda match: "[" + " ".join(match.group(1).split()) + "]",
        text,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        default=date.today(),
        help="the day to collect, as YYYY-MM-DD. Defaults to today.",
    )
    day = parser.parse_args().date

    examples = []
    for level in LEVELS:
        try:
            examples.append(fetch_sudoku_details(f"{BASE_URL}{day}/{level}"))
        except (requests.RequestException, ValueError, ElementTree.ParseError) as error:
            print(f"{day} {level}: {error}", file=sys.stderr)
    if not examples:
        sys.exit(f"No puzzles collected for {day}")

    path = FIXTURES / f"sudoku_data-{day}.json"
    path.write_text(to_json(examples) + "\n")
    print(f"Saved {len(examples)} puzzles to {path}")


if __name__ == "__main__":
    main()
