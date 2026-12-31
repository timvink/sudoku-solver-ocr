"""The web app: read a sudoku from a photo and show the next move."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from collections import OrderedDict
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from webapp.analysis import analyse
from webapp.ocr import Scan, ScanError, read_photo

HERE = Path(__file__).parent
STATIC = HERE / "static"
EXAMPLES = json.loads((HERE / "examples.json").read_text())

MAX_PHOTO_BYTES = 15 * 1024 * 1024
# The first bytes of the kinds of image that are accepted.
SIGNATURES = {
    "image/jpeg": (b"\xff\xd8\xff", ".jpg"),
    "image/png": (b"\x89PNG\r\n\x1a\n", ".png"),
    "image/webp": (b"RIFF", ".webp"),
}
GRID = re.compile(r"[1-9.]{81}")

_scans: OrderedDict[str, Scan] = OrderedDict()
_codex = asyncio.Semaphore(2)


def error(message: str, status: int) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


async def examples(request: Request) -> JSONResponse:
    listed = [
        {key: example[key] for key in ("id", "title", "author", "license", "source")}
        | {"image": f"/examples/{example['id']}.jpg"}
        for example in EXAMPLES
    ]
    return JSONResponse(listed)


async def scan(request: Request) -> JSONResponse:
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
        if kind not in SIGNATURES:
            return error("Send a JPEG, PNG or WebP image", 415)
        image = b""
        async for chunk in request.stream():
            image += chunk
            if len(image) > MAX_PHOTO_BYTES:
                return error("The photo is larger than 15 MB", 413)
        signature, suffix = SIGNATURES[kind]
        if not image.startswith(signature):
            return error("That is not a JPEG, PNG or WebP image", 415)

    key = hashlib.sha256(image).hexdigest()
    if "fresh" in request.query_params:
        _scans.pop(key, None)
    if key not in _scans:
        try:
            async with _codex:
                _scans[key] = await read_photo(image, suffix)
        except ScanError as failure:
            return error(str(failure), 422)
        while len(_scans) > 64:
            _scans.popitem(last=False)
    _scans.move_to_end(key)
    found = _scans[key]
    return JSONResponse(await run_in_threadpool(analyse, found.given, found.filled))


async def solve(request: Request) -> JSONResponse:
    """Analyse a grid that the user corrected."""
    if request.headers.get("content-type") != "application/json":
        return error("Send JSON", 415)
    try:
        body = await request.json()
        given, filled = body["given"], body["filled"]
        if not (GRID.fullmatch(given) and GRID.fullmatch(filled)):
            raise ValueError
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
