"""The codes of the openings, from A00 to E99, and their names, from Lichess's list."""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib.resources import files

import chess

from chess_scriptorium.keys import Key, key_of

HEADER = "eco\tname\tpgn"
MOVE_NUMBER = re.compile(r"\d+\.+")


@dataclass(frozen=True)
class Line:
    """A row of the list, with the position its moves reach."""

    code: str
    name: str
    moves: tuple[str, ...]
    key: Key


@dataclass(frozen=True)
class Openings:
    positions: Mapping[Key, Line]
    lines: Mapping[str, tuple[Line, ...]]
    """All those of each code."""


def split_name(name: str) -> tuple[str, str | None]:
    """The opening and its variation: "Opening: Variation, Subvariation, more" gives the
    first two. An opening with a comma before the colon is cut there."""
    opening, _, rest = name.partition(": ")
    return opening.split(", ")[0], rest.split(", ")[0] if rest else None


def parse_lines(text: str) -> list[Line]:
    """The rows of one of the list's files."""
    header, *rows = text.splitlines()
    if header != HEADER:
        raise ValueError(f"Not a file of openings' names: it begins with {header!r}")
    return [_parse_row(row) for row in rows]


def _parse_row(row: str) -> Line:
    code, name, pgn = row.split("\t")
    board = chess.Board()
    moves: list[str] = []
    for word in pgn.split():
        if not MOVE_NUMBER.fullmatch(word):
            move = board.parse_san(word)
            moves.append(board.san(move))
            board.push(move)
    return Line(code, name, tuple(moves), key_of(board))


def index(lines: Iterable[Line]) -> Openings:
    """If two lines reach the same position, the first gives its code and its name."""
    positions: dict[Key, Line] = {}
    by_code: dict[str, list[Line]] = {}
    for line in lines:
        positions.setdefault(line.key, line)
        by_code.setdefault(line.code, []).append(line)
    return Openings(positions, {code: tuple(found) for code, found in by_code.items()})


def read_lines() -> list[Line]:
    """The whole list, in its own order."""
    folder = files("chess_scriptorium").joinpath("names")
    return [
        line
        for volume in "abcde"
        for line in parse_lines(folder.joinpath(f"{volume}.tsv").read_text(encoding="utf-8"))
    ]
