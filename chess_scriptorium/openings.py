"""The openings' names, from Lichess's list, and the headings made from them."""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib.resources import files
from typing import NamedTuple

import chess

from chess_scriptorium.keys import Key, key_of

Heading = tuple[str, ...]
"""Chapter, section and subsection: from one to three parts of a name."""

HEADER = "eco\tname\tpgn"
MOVE_NUMBER = re.compile(r"\d+\.+")


class Remains(NamedTuple):
    """What a position still has of what is never regained once lost."""

    unmoved: int
    """The squares of the pawns never moved, and of the rooks that may castle."""
    pieces: int

    def may_lead_to(self, other: "Remains") -> bool:
        return other.pieces <= self.pieces and other.unmoved & ~self.unmoved == 0


def remains_of(board: chess.Board) -> Remains:
    pawns = board.pawns & (
        (board.occupied_co[chess.WHITE] & chess.BB_RANK_2)
        | (board.occupied_co[chess.BLACK] & chess.BB_RANK_7)
    )
    return Remains(pawns | board.clean_castling_rights(), chess.popcount(board.occupied))


@dataclass(frozen=True)
class Line:
    """A row of the list, with the position its moves reach."""

    eco: str
    name: str
    plies: int
    key: Key
    remains: Remains


@dataclass(frozen=True, order=True)
class Rank:
    """The place of a heading among the others: compared field by field."""

    eco: str
    plies: int
    heading: Heading


@dataclass(frozen=True)
class Openings:
    names: Mapping[Key, str]
    ranks: Mapping[Heading, Rank]
    ends: tuple[Remains, ...]
    """What the named positions have left: only those that no other makes superfluous."""

    def may_follow(self, remains: Remains) -> bool:
        """False when no named position can be reached any more. True is only a maybe."""
        return any(remains.may_lead_to(end) for end in self.ends)


def heading_of(name: str) -> Heading:
    """The headings a name goes under.

    "Opening: Variation, Subvariation, more" gives the first three. An opening
    with a comma before the colon is cut there.
    """
    opening, _, rest = name.partition(": ")
    chapter = opening.split(", ")[0]
    return (chapter, *rest.split(", ")[:2]) if rest else (chapter,)


def parse_lines(text: str) -> list[Line]:
    """The rows of one of the list's files."""
    header, *rows = text.splitlines()
    if header != HEADER:
        raise ValueError(f"Not a file of openings' names: it begins with {header!r}")
    return [_parse_row(row) for row in rows]


def _parse_row(row: str) -> Line:
    eco, name, pgn = row.split("\t")
    board = chess.Board()
    for word in pgn.split():
        if not MOVE_NUMBER.fullmatch(word):
            board.push_san(word)
    return Line(eco, name, board.ply(), key_of(board), remains_of(board))


def index(lines: Iterable[Line]) -> Openings:
    """If two lines reach the same position, the first gives the name."""
    names: dict[Key, str] = {}
    shortest: dict[Heading, tuple[int, str]] = {}
    remains: set[Remains] = set()
    for line in lines:
        names.setdefault(line.key, line.name)
        remains.add(line.remains)
        whole = heading_of(line.name)
        for depth in range(1, len(whole) + 1):
            heading = whole[:depth]
            found = (line.plies, line.eco)
            shortest[heading] = min(shortest.get(heading, found), found)
    ranks = {heading: Rank(eco, plies, heading) for heading, (plies, eco) in shortest.items()}
    # Whatever may lead to one that leads to another may lead to the other.
    ends = [
        one
        for one in sorted(remains)
        if not any(one != other and one.may_lead_to(other) for other in remains)
    ]
    return Openings(names, ranks, tuple(ends))


def read_lines() -> list[Line]:
    """The whole list, in its own order."""
    folder = files("chess_scriptorium").joinpath("names")
    return [
        line
        for volume in "abcde"
        for line in parse_lines(folder.joinpath(f"{volume}.tsv").read_text(encoding="utf-8"))
    ]
