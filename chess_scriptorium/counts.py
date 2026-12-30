"""How many games played each move from each position."""

import hashlib
import os
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from compression import zstd
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple, TextIO

import chess
import chess.pgn

from chess_scriptorium.keys import START, Key, board_of, key_of
from chess_scriptorium.openings import Line, Openings, Remains, remains_of

FORMAT = "1"
"""To be changed with the rules of counting, so that older counts are made again."""

CACHED_MOVES = 1 << 20
PROGRESS_EVERY = 10_000


class UnreadableGame(ValueError):
    """A move that cannot be read or is illegal."""


@dataclass(frozen=True)
class RawGame:
    moves: tuple[str, ...]
    """As written in the PGN: not checked."""
    standard: bool
    """Not a variant, and from the usual starting position."""


class Edge(NamedTuple):
    """A move from a position to another."""

    source: Key
    san: str
    target: Key


Counts = Mapping[Edge, int]
"""The games that played each move. A game counts once for each."""


class _Step(NamedTuple):
    edge: Edge
    remains: Remains


class _Reader(chess.pgn.BaseVisitor[RawGame]):
    """Collects a game's moves without playing them, which takes most of the time."""

    def __init__(self) -> None:
        self._moves: list[str] = []
        self._standard = True

    def visit_header(self, tagname: str, tagvalue: str) -> None:
        if tagname == "Variant" and tagvalue.lower() not in ("standard", "from position"):
            self._standard = False
        if tagname == "FEN" and tagvalue.split()[:4] != START.split():
            self._standard = False

    def end_headers(self) -> chess.pgn.SkipType | None:
        return None if self._standard else chess.pgn.SKIP

    def begin_parse_san(self, board: chess.Board, san: str) -> chess.pgn.SkipType | None:
        self._moves.append(san)
        # The parser sees a variation only after a move: any will do.
        board.push(chess.Move.null())
        return chess.pgn.SKIP

    def begin_variation(self) -> chess.pgn.SkipType | None:
        return chess.pgn.SKIP

    def result(self) -> RawGame:
        return RawGame(tuple(self._moves), self._standard)


def read_games(handle: TextIO) -> Iterator[RawGame]:
    while (game := chess.pgn.read_game(handle, Visitor=_Reader)) is not None:
        yield game


def read_files(paths: Iterable[Path]) -> Iterator[RawGame]:
    for path in paths:
        with _open(path) as handle:
            yield from read_games(handle)


def _open(path: Path) -> TextIO:
    """Old collections are not always UTF-8: only players' names suffer from it."""
    if path.suffix == ".zst":
        return zstd.open(path, "rt", encoding="utf-8", errors="replace")
    return path.open(encoding="utf-8", errors="replace")


def _step(source: Key, written: str) -> _Step | None:
    """The move as the book writes it, or None if it cannot be played."""
    board = board_of(source)
    try:
        move = board.parse_san(written)
    except ValueError:
        return None
    if not move:
        return None
    san = board.san(move)
    board.push(move)
    return _Step(Edge(source, san, key_of(board)), remains_of(board))


def count_whole(games: Iterable[RawGame]) -> Counts:
    """The user's games, to their last move."""
    step = lru_cache(maxsize=CACHED_MOVES)(_step)
    counts: Counter[Edge] = Counter()
    for game in games:
        if not game.standard:
            continue
        position = START
        edges: set[Edge] = set()
        for number, written in enumerate(game.moves):
            found = step(position, written)
            if found is None:
                raise UnreadableGame(f"Half-move {number + 1} cannot be read: {written}")
            edges.add(found.edge)
            position = found.edge.target
        counts.update(edges)
    return dict(counts)


def count_named(
    games: Iterable[RawGame],
    openings: Openings,
    progress: Callable[[int], None] = lambda read: None,
) -> Counts:
    """The master games, each to its last named position.

    A move that cannot be read ends its game: a collection always has some.
    """
    step = lru_cache(maxsize=CACHED_MOVES)(_step)
    may_follow = lru_cache(maxsize=CACHED_MOVES)(openings.may_follow)
    counts: Counter[Edge] = Counter()
    for read, game in enumerate(games, start=1):
        if read % PROGRESS_EVERY == 0:
            progress(read)
        if not game.standard:
            continue
        position = START
        edges: list[Edge] = []
        named = 0
        for written in game.moves:
            found = step(position, written)
            if found is None:
                break
            edges.append(found.edge)
            position = found.edge.target
            if position in openings.names:
                named = len(edges)
            if not may_follow(found.remains):
                break
        counts.update(set(edges[:named]))
    return dict(counts)


def fingerprint(paths: Sequence[Path], lines: Iterable[Line]) -> str:
    """Changes when the master games' files or the openings' names do."""
    digest = hashlib.sha256(FORMAT.encode())
    for path in sorted(paths):
        stat = path.stat()
        digest.update(f"\n{path.name}\t{stat.st_size}\t{stat.st_mtime_ns}".encode())
    for line in lines:
        digest.update(f"\n{line.key}".encode())
    return digest.hexdigest()


def save(counts: Counts, mark: str, path: Path) -> None:
    """Written beside and then renamed: never half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    with partial.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(f"{mark}\n")
        for edge, games in counts.items():
            handle.write(f"{edge.source}\t{edge.san}\t{edge.target}\t{games}\n")
    os.replace(partial, path)


def load(mark: str, path: Path) -> Counts | None:
    """The counts saved with this fingerprint, or None if there are none."""
    if not path.exists():
        return None
    counts: dict[Edge, int] = {}
    # Each position is in many rows: kept once.
    keys: dict[str, Key] = {}
    with path.open(encoding="utf-8", newline="\n") as handle:
        if handle.readline().rstrip("\n") != mark:
            return None
        for row in handle:
            source, san, target, games = row.rstrip("\n").split("\t")
            edge = Edge(
                keys.setdefault(source, Key(source)), san, keys.setdefault(target, Key(target))
            )
            counts[edge] = int(games)
    return counts
