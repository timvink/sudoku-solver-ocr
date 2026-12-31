"""Read a sudoku from a photo with the Codex CLI."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent
PROMPT = (HERE / "prompt.md").read_bytes()
SCHEMA = HERE / "schema.json"

MODEL = os.environ.get("SUDOKU_CODEX_MODEL")
EFFORT = os.environ.get("SUDOKU_CODEX_EFFORT", "low")
TIMEOUT = float(os.environ.get("SUDOKU_CODEX_TIMEOUT", "180"))
# Codex may read its working directory and what its tools need to run, and
# write nothing. The home directory of the user stays out of reach.
READ_ONLY_HERE = '{":minimal"="read",":workspace_roots"="read"}'


class ScanError(Exception):
    """The photo could not be read. The message is written for the user."""


@dataclass(frozen=True)
class Scan:
    """
    The digits in a photo, as two strings of 81 characters with `.` for empty.

    `given` holds the digits printed as part of the puzzle, `filled` the
    digits that the solver wrote in.
    """

    given: str
    filled: str


def parse(answer: str) -> Scan:
    """Turn the answer of the model into a Scan."""
    try:
        data = json.loads(answer)
        if not data["found"]:
            raise ScanError("No sudoku found in this photo")
        rows = data["rows"]
        cells = [value for row in rows for value in row]
        if len(rows) != 9 or any(len(row) != 9 for row in rows):
            raise ValueError("not 9 rows of 9 cells")
        if any(type(value) is not int or abs(value) > 9 for value in cells):
            raise ValueError("not a digit")
    except (ValueError, KeyError, TypeError) as error:
        raise ScanError("The photo could not be read as a sudoku") from error
    return Scan(
        given="".join(str(v) if v > 0 else "." for v in cells),
        filled="".join(str(-v) if v < 0 else "." for v in cells),
    )


async def read_photo(image: bytes, suffix: str) -> Scan:
    """
    Ask Codex for the digits in a photo.

    Codex runs without the user's own configuration, so without their MCP
    servers and rules, in a directory that holds nothing but the photo. It
    cannot write, and cannot read the home directory of the user. Its answer
    must match `schema.json`, and only digits are taken from it.

    Args:
        image: The photo.
        suffix: The file extension that fits the photo, such as `.jpg`.
    """
    codex = shutil.which("codex")
    if codex is None:
        raise ScanError("The Codex CLI is not installed: reading a photo needs it")

    with tempfile.TemporaryDirectory(prefix="sudoku-scan-") as workdir:
        photo = Path(workdir, f"photo{suffix}")
        photo.write_bytes(image)
        answer = Path(workdir, "answer.json")
        command = [
            codex,
            "exec",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "--skip-git-repo-check",
            *("--config", 'default_permissions="photo"'),
            *("--config", f"permissions.photo.filesystem={READ_ONLY_HERE}"),
            *("--color", "never"),
            *("--cd", workdir),
            *("--output-schema", str(SCHEMA)),
            *("--output-last-message", str(answer)),
            *("--config", f"model_reasoning_effort={json.dumps(EFFORT)}"),
            *(("--model", MODEL) if MODEL else ()),
            *("--image", str(photo)),
            "-",
        ]
        process = await asyncio.create_subprocess_exec(
            *command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            _, stderr = await asyncio.wait_for(process.communicate(PROMPT), TIMEOUT)
        except asyncio.TimeoutError as error:
            process.kill()
            await process.wait()
            raise ScanError("Reading the photo took too long") from error
        finally:
            if process.returncode is None:
                process.kill()

        if process.returncode != 0 or not answer.exists():
            detail = stderr.decode(errors="replace").strip().splitlines()[-1:]
            raise ScanError(f"Codex could not read the photo. {' '.join(detail)}")
        return parse(answer.read_text())
