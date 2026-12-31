from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sudoku_solver_tim.puzzle import Cell, Group

Position = tuple[int, int]
Mark = tuple[int, int, int]
"""Row, column and digit. Rows and columns count from 0."""


@dataclass(frozen=True)
class Step:
    """
    One move: the technique that found it, what it changes and why.

    `placements` are digits to write, `eliminations` are candidates to remove.
    A strategy fills in `technique` with its own name.
    `cells`, `digits`, `houses` and `links` describe the pattern behind the move,
    so that a user interface can draw it.
    """

    technique: str
    reason: str
    placements: tuple[Mark, ...] = ()
    eliminations: tuple[Mark, ...] = ()
    cells: tuple[Position, ...] = ()
    digits: tuple[int, ...] = ()
    houses: tuple[tuple[str, int], ...] = ()
    links: tuple[tuple[Position, Position], ...] = ()

    @classmethod
    def build(
        cls,
        reason: str,
        *,
        place: Iterable[tuple[Cell, int]] = (),
        eliminate: Iterable[tuple[Cell, int]] = (),
        cells: Iterable[Cell] = (),
        digits: Iterable[int] = (),
        houses: Iterable[Group] = (),
        links: Iterable[tuple[Cell, Cell]] = (),
    ) -> Step:
        return cls(
            technique="",
            reason=reason,
            placements=tuple(sorted({(*c.pos, d) for c, d in place})),
            eliminations=tuple(sorted({(*c.pos, d) for c, d in eliminate})),
            cells=tuple(dict.fromkeys(c.pos for c in cells)),
            digits=tuple(sorted(set(digits))),
            houses=tuple(dict.fromkeys((h.kind, h.id) for h in houses)),
            links=tuple((a.pos, b.pos) for a, b in links),
        )

    def to_dict(self) -> dict:
        return {
            "technique": self.technique,
            "reason": self.reason,
            "placements": [list(m) for m in self.placements],
            "eliminations": [list(m) for m in self.eliminations],
            "cells": [list(p) for p in self.cells],
            "digits": list(self.digits),
            "houses": [list(h) for h in self.houses],
            "links": [[list(a), list(b)] for a, b in self.links],
        }

    def __str__(self) -> str:
        return f"{self.technique}: {self.reason}"


def join(items: Iterable[object]) -> str:
    """Write `[1, 2, 3]` as `1, 2 and 3`."""
    words = [str(i) for i in items]
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} and {words[-1]}"


def name_houses(houses: Iterable[Group]) -> str:
    """Write rows 1 and 4 as `rows 2 and 5`: houses of one kind, counted from 1."""
    houses = list(houses)
    label = houses[0].label
    if len(houses) == 1:
        return f"{label} {houses[0].id + 1}"
    plural = "boxes" if label == "box" else f"{label}s"
    return f"{plural} {join(h.id + 1 for h in houses)}"
