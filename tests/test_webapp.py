import asyncio
import json

import pytest

from sudoku_solver_tim import Puzzle
from webapp import server
from webapp.analysis import analyse
from webapp.ocr import Scan, ScanError, parse

GIVEN = (
    "53..7....6..195....98....6.8...6...34..8.3..17...2...6.6....28....419..5....8..79"
)
SOLUTION = (
    "534678912672195348198342567859761423426853791713924856961537284287419635345286179"
)
EMPTY = "." * 81
JPEG = b"\xff\xd8\xff\xe0 a photo"


def put(string: str, index: int, digit: str) -> str:
    return string[:index] + digit + string[index + 1 :]


def test_analyse_lists_the_moves_to_the_solution():
    result = analyse(GIVEN, EMPTY)

    assert result["status"] == "ok"
    assert result["solution"] == SOLUTION
    puzzle = Puzzle.from_string(GIVEN)
    for step in result["steps"]:
        assert step["level"] in {"easy", "medium", "advanced", "master"}
        for row, column, digit in step["placements"]:
            puzzle.cell(row, column).set_solution(digit)
    assert puzzle.to_string() == SOLUTION


def test_analyse_keeps_the_digits_of_the_solver_apart():
    result = analyse(GIVEN, put(EMPTY, 2, "4"))

    assert result["status"] == "ok"
    assert result["filled"] == put(EMPTY, 2, "4")
    assert len(result["steps"]) == len(analyse(GIVEN, EMPTY)["steps"]) - 1


def test_analyse_finds_the_mistakes_of_the_solver():
    """A wrong digit that breaks no rule yet, and one that does."""
    for wrong in ("1", "5"):
        result = analyse(GIVEN, put(put(EMPTY, 2, wrong), 3, "6"))

        assert result["status"] == "mistakes"
        assert result["mistakes"] == [[0, 2, 4]]
        assert result["solution"] == SOLUTION
        assert len(result["steps"]) == len(analyse(GIVEN, EMPTY)["steps"]) - 1
    assert result["conflicts"] == [[0, 0], [0, 2]]


def test_analyse_reports_what_is_wrong_with_the_printed_digits():
    assert analyse(put(GIVEN, 2, "5"), EMPTY)["status"] == "conflict"
    assert analyse(put(GIVEN, 2, "1"), EMPTY)["status"] == "unsolvable"

    ambiguous = analyse(EMPTY, EMPTY)
    assert ambiguous["status"] == "ambiguous"
    assert ambiguous["solution"] is None
    assert ambiguous["steps"] == []


def test_analyse_a_solved_puzzle():
    result = analyse(
        GIVEN, "".join("." if g != "." else s for g, s in zip(GIVEN, SOLUTION))
    )

    assert result["status"] == "solved"
    assert result["steps"] == []


def test_parse_the_answer_of_the_model():
    rows = [[0] * 9 for _ in range(9)]
    rows[0][:3] = [5, 3, -4]
    scan = parse(json.dumps({"found": True, "rows": rows}))

    assert scan == Scan(
        given=put(put(EMPTY, 0, "5"), 1, "3"), filled=put(EMPTY, 2, "4")
    )


@pytest.mark.parametrize(
    "answer",
    [
        "not json",
        "{}",
        '{"found": true, "rows": []}',
        json.dumps({"found": True, "rows": [[0] * 9] * 8 + [[0] * 8]}),
        json.dumps({"found": True, "rows": [[0] * 9] * 8 + [[0] * 8 + [10]]}),
        json.dumps({"found": True, "rows": [[0] * 9] * 8 + [[0] * 8 + ["1"]]}),
        json.dumps({"found": False, "rows": []}),
    ],
)
def test_parse_rejects_anything_but_a_grid(answer):
    with pytest.raises(ScanError):
        parse(answer)


def call(method: str, path: str, body: bytes = b"", **headers: str) -> tuple[int, dict]:
    """Send one request to the app. Returns the status and the JSON of the answer."""
    path, _, query = path.partition("?")
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "query_string": query.encode(),
        "headers": [
            (name.replace("_", "-").encode(), value.encode())
            for name, value in ({"host": "localhost"} | headers).items()
        ],
    }
    sent = []

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(server.app(scope, receive, send))
    content = b"".join(
        m.get("body", b"") for m in sent if m["type"] == "http.response.body"
    )
    return sent[0]["status"], json.loads(content) if content.startswith(
        (b"{", b"[")
    ) else {}


@pytest.fixture
def reader(monkeypatch):
    """Replace Codex: count the photos it is asked to read."""
    photos = []

    async def read_photo(image, suffix):
        photos.append((image, suffix))
        return Scan(given=GIVEN, filled=put(EMPTY, 2, "4"))

    monkeypatch.setattr(server, "read_photo", read_photo)
    server._scans.clear()
    return photos


def test_scan_reads_a_photo_once(reader):
    for _ in range(2):
        status, result = call("POST", "/api/scan", JPEG, content_type="image/jpeg")
        assert status == 200
        assert result["status"] == "ok"
        assert result["given"] == GIVEN
    assert reader == [(JPEG, ".jpg")]

    call("POST", "/api/scan?fresh=1", JPEG, content_type="image/jpeg")
    assert len(reader) == 2


def test_scans_of_one_photo_share_one_reading(monkeypatch):
    readings = []

    async def read_photo(image, suffix):
        readings.append(image)
        await asyncio.sleep(0.01)
        return Scan(given=GIVEN, filled=EMPTY)

    async def read_twice():
        return await asyncio.gather(
            server.read_once(JPEG, ".jpg", fresh=False),
            server.read_once(JPEG, ".jpg", fresh=False),
        )

    monkeypatch.setattr(server, "read_photo", read_photo)
    server._scans.clear()

    assert asyncio.run(read_twice()) == [Scan(given=GIVEN, filled=EMPTY)] * 2
    assert readings == [JPEG]
    assert server._reading == {}


def test_the_newest_reading_of_a_photo_is_kept(monkeypatch):
    """A slow reading must not replace the fresh one that was asked for after it."""
    answers = iter([("old", 0.03), ("new", 0.01)])

    async def read_photo(image, suffix):
        name, delay = next(answers)
        await asyncio.sleep(delay)
        return Scan(given=GIVEN, filled=name)

    async def read_then_refresh():
        old = asyncio.create_task(server.read_once(JPEG, ".jpg", fresh=False))
        await asyncio.sleep(0)
        new = await server.read_once(JPEG, ".jpg", fresh=True)
        again = await server.read_once(JPEG, ".jpg", fresh=False)
        return (await old).filled, new.filled, again.filled

    monkeypatch.setattr(server, "read_photo", read_photo)
    server._scans.clear()

    assert asyncio.run(read_then_refresh()) == ("old", "new", "new")


def test_a_failed_reading_is_forgotten(monkeypatch):
    """Also when the request that asked for it went away before it failed."""

    async def read_photo(image, suffix):
        await asyncio.sleep(0.01)
        raise ScanError("No sudoku found in this photo")

    async def ask_and_leave():
        request = asyncio.create_task(server.read_once(JPEG, ".jpg", fresh=False))
        await asyncio.sleep(0)
        (reading,) = server._reading.values()
        request.cancel()
        await asyncio.wait([reading])
        return dict(server._reading), dict(server._scans)

    monkeypatch.setattr(server, "read_photo", read_photo)
    server._scans.clear()

    assert asyncio.run(ask_and_leave()) == ({}, {})


def test_scan_refuses_what_is_not_a_photo(reader):
    assert call("POST", "/api/scan", JPEG, content_type="text/plain")[0] == 415
    assert call("POST", "/api/scan", b"<html>", content_type="image/jpeg")[0] == 415
    sound = b"RIFF\x00\x00\x00\x00WAVEfmt "
    assert call("POST", "/api/scan", sound, content_type="image/webp")[0] == 415
    assert call("POST", "/api/scan?example=../../secret")[0] == 404
    too_large = JPEG + bytes(server.MAX_PHOTO_BYTES)
    assert call("POST", "/api/scan", too_large, content_type="image/jpeg")[0] == 413
    assert reader == []


def test_scan_reports_a_photo_without_a_sudoku(monkeypatch):
    async def read_photo(image, suffix):
        raise ScanError("No sudoku found in this photo")

    monkeypatch.setattr(server, "read_photo", read_photo)
    server._scans.clear()

    status, result = call("POST", "/api/scan", JPEG, content_type="image/jpeg")
    assert (status, result) == (422, {"error": "No sudoku found in this photo"})


def test_solve():
    body = json.dumps({"given": GIVEN, "filled": EMPTY}).encode()
    status, result = call("POST", "/api/solve", body, content_type="application/json")
    assert status == 200
    assert result["solution"] == SOLUTION

    assert call("POST", "/api/solve", body, content_type="text/plain")[0] == 415
    too_large = json.dumps({"given": GIVEN, "filled": EMPTY, "more": "x" * 2000})
    for bad in (
        b"{}",
        b"[]",
        b"nonsense",
        too_large.encode(),
        json.dumps({"given": "1", "filled": EMPTY}).encode(),
    ):
        assert (
            call("POST", "/api/solve", bad, content_type="application/json")[0] == 400
        )


def test_only_this_machine_is_served():
    assert call("GET", "/api/examples")[0] == 200
    assert call("GET", "/api/examples", host="evil.example")[0] == 400
