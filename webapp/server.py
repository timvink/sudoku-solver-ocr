"""The web app: read a sudoku from a photo and show the next move."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from collections import OrderedDict
from functools import partial
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import ClientDisconnect, Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from webapp.analysis import analyse
from webapp.ocr import Scan, ScanError, read_photo

HERE = Path(__file__).parent
STATIC = HERE / "static"
EXAMPLES = json.loads((HERE / "examples.json").read_text())

MAX_PHOTO_BYTES = 15 * 1024 * 1024
SUFFIXES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
GRID = re.compile(r"[1-9.]{81}")

_scans: OrderedDict[str, Scan] = OrderedDict()
_reading: dict[str, asyncio.Task[Scan]] = {}
_codex = asyncio.Semaphore(2)


def error(message: str, status: int) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


def is_image(data: bytes, kind: str) -> bool:
    """Whether the data starts the way an image of this kind does."""
    if kind == "image/jpeg":
        return data.startswith(b"\xff\xd8\xff")
    if kind == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    return data.startswith(b"RIFF") and data[8:12] == b"WEBP"


async def read_body(request: Request, limit: int) -> bytes | None:
    """The body of the request, or None when it is larger than the limit."""
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            return None
    return body


async def examples(request: Request) -> JSONResponse:
    listed = [
        {key: example[key] for key in ("id", "title", "author", "license", "source")}
        | {"image": f"/examples/{example['id']}.jpg"}
        for example in EXAMPLES
    ]
    return JSONResponse(listed)


async def _read(image: bytes, suffix: str) -> Scan:
    async with _codex:
        return await read_photo(image, suffix)


def _finished(key: str, task: asyncio.Task[Scan]) -> None:
    """Keep the reading of a photo, unless a newer reading was asked for."""
    newest = _reading.get(key) is task
    if newest:
        del _reading[key]
    if task.cancelled() or task.exception() is not None or not newest:
        return
    _scans[key] = task.result()
    while len(_scans) > 64:
        _scans.popitem(last=False)


async def read_once(image: bytes, suffix: str, fresh: bool) -> Scan:
    """
    Read a photo, or reuse the reading of the same photo.

    Requests for a photo that is being read wait for that reading. With
    `fresh` the photo is read again, and that reading replaces older ones.
    """
    key = hashlib.sha256(image).hexdigest()
    if fresh:
        _scans.pop(key, None)
    elif key in _scans:
        _scans.move_to_end(key)
        return _scans[key]

    task = None if fresh else _reading.get(key)
    if task is None:
        task = _reading[key] = asyncio.create_task(_read(image, suffix))
        task.add_done_callback(partial(_finished, key))
    # Shielded: a request that goes away must not stop a reading that other
    # requests wait for.
    return await asyncio.shield(task)


async def scan(request: Request) -> Response:
    """
    Read the sudoku in a photo and analyse it.

    The photo is the body of the request, or the example named in `?example=`.
    A photo that was read before is not read again, unless `?fresh=1` is given.
    """
    if example_id := request.query_params.get("example"):
        if example_id not in {example["id"] for example in EXAMPLES}:
            return error("Unknown example", 404)
        image = (STATIC / "examples" / f"{example_id}.jpg").read_bytes()
        suffix = ".jpg"
    else:
        # A page on another site cannot send these content types without
        # asking first, so it cannot start a scan.
        kind = request.headers.get("content-type", "")
        if kind not in SUFFIXES:
            return error("Send a JPEG, PNG or WebP image", 415)
        try:
            body = await read_body(request, MAX_PHOTO_BYTES)
        except ClientDisconnect:
            return Response(status_code=400)
        if body is None:
            return error("The photo is larger than 15 MB", 413)
        if not is_image(body, kind):
            return error("That is not a JPEG, PNG or WebP image", 415)
        image, suffix = body, SUFFIXES[kind]

    try:
        found = await read_once(image, suffix, "fresh" in request.query_params)
    except ScanError as failure:
        return error(str(failure), 422)
    return JSONResponse(await run_in_threadpool(analyse, found.given, found.filled))


async def solve(request: Request) -> Response:
    """Analyse a grid that the user corrected."""
    if request.headers.get("content-type") != "application/json":
        return error("Send JSON", 415)
    try:
        body = json.loads(await read_body(request, 1024) or b"")
        given, filled = body["given"], body["filled"]
        if not (GRID.fullmatch(given) and GRID.fullmatch(filled)):
            raise ValueError
    except ClientDisconnect:
        return Response(status_code=400)
    except (ValueError, KeyError, TypeError):
        return error("Send given and filled as 81 digits, with . for empty", 400)
    return JSONResponse(await run_in_threadpool(analyse, given, filled))


app = Starlette(
    routes=[
        Route("/api/examples", examples),
        Route("/api/scan", scan, methods=["POST"]),
        Route("/api/solve", solve, methods=["POST"]),
        Mount("/", StaticFiles(directory=STATIC, html=True)),
    ],
    # The server is for this machine only: refuse requests that reach it
    # under another name.
    middleware=[
        Middleware(
            # ty does not match the class to the protocol Starlette declares.
            TrustedHostMiddleware,  # ty: ignore[invalid-argument-type]
            allowed_hosts=["localhost", "127.0.0.1", "[::1]"],
        )
    ],
)
