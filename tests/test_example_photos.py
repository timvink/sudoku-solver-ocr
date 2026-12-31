import asyncio
import json
import os
from pathlib import Path

import pytest

from webapp.analysis import analyse
from webapp.ocr import read_photo

WEBAPP = Path(__file__).parent.parent / "webapp"
EXAMPLES = json.loads((WEBAPP / "examples.json").read_text())
"""The example photos, with the digits in them as checked by eye."""

by_id = pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["id"])


def photo(example: dict) -> Path:
    return WEBAPP / "static" / "examples" / f"{example['id']}.jpg"


def test_every_photo_is_an_example():
    photos = {path.stem for path in (WEBAPP / "static" / "examples").glob("*.jpg")}
    assert photos == {example["id"] for example in EXAMPLES}
    assert 5 <= len(EXAMPLES) <= 10


@by_id
def test_example_has_a_credit_and_a_puzzle_to_solve(example):
    assert photo(example).read_bytes().startswith(b"\xff\xd8\xff")
    assert example["author"] and example["license"].startswith("CC BY")
    assert example["source"].startswith("https://")

    result = analyse(example["given"], example["filled"])
    assert result["status"] == "ok"
    assert result["steps"]


@pytest.mark.skipif(
    not os.environ.get("LIVE_OCR"), reason="LIVE_OCR=1 reads the photos with Codex"
)
@by_id
def test_codex_reads_the_example(example):
    scan = asyncio.run(read_photo(photo(example).read_bytes(), ".jpg"))

    assert scan.given == example["given"]
    assert scan.filled == example["filled"]
