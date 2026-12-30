"""Games: read from PGN, then played, so that each move has the position after it."""

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple, TextIO

import chess
import chess.pgn

from chess_scriptorium.keys import START, Key, board_of, key_of

DRAW = "1/2-1/2"
UNKNOWN = "*"
RESULTS = ("1-0", "0-1", DRAW, UNKNOWN)

CACHED_MOVES = 1 << 20


class Ending(StrEnum):
    """How a game ended, as the book says it."""

    UNKNOWN = ""
    CHECKMATE = "checkmate"
    RESIGNATION = "resignation"
    TIMEOUT = "timeout"
    ABANDONMENT = "abandonment"
    STALEMATE = "stalemate"
    REPETITION = "repetition"
    FIFTY_MOVES = "50 moves"
    MATERIAL = "insufficient material"
    AGREEMENT = "agreement"


class UnreadableGame(ValueError):
    """A move that cannot be read or is illegal."""


@dataclass(frozen=True)
class RawGame:
    moves: tuple[str, ...]
    """As written: not checked."""
    standard: bool
    """Not a variant, and from the usual starting position."""
    result: str = UNKNOWN
    ending: Ending = Ending.UNKNOWN
    """As the site has it: agreement can stand for any draw."""


@dataclass(frozen=True, order=True)
class Game:
    """Nothing here says who played it, where or when."""

    moves: tuple[str, ...]
    result: str
    ending: Ending
    keys: tuple[Key, ...]
    """The position after each move."""


class _Step(NamedTuple):
    san: str
    key: Key


class _Reader(chess.pgn.BaseVisitor[RawGame]):
    """Collects a game's moves without playing them."""

    def __init__(self) -> None:
        self._moves: list[str] = []
        self._standard = True
        self._result = UNKNOWN
        self._ending = Ending.UNKNOWN

    def visit_header(self, tagname: str, tagvalue: str) -> None:
        if tagname == "Variant" and tagvalue.lower() not in ("standard", "from position"):
            self._standard = False
        if tagname == "FEN" and tagvalue.split()[:4] != START.split():
            self._standard = False
        if tagname == "Result" and tagvalue in RESULTS:
            self._result = tagvalue
        # Chess.com writes here a sentence with the winner's name, which is never one of these.
        if tagname == "Termination" and tagvalue in list(Ending):
            self._ending = Ending(tagvalue)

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
        return RawGame(tuple(self._moves), self._standard, self._result, self._ending)


def read_games(handle: TextIO) -> Iterator[RawGame]:
    while (game := chess.pgn.read_game(handle, Visitor=_Reader)) is not None:
        yield game


def read_file(path: Path) -> list[RawGame]:
    with path.open(encoding="utf-8") as handle:
        return list(read_games(handle))


def play(games: Iterable[RawGame]) -> list[Game]:
    """In an order of their own, whatever that of the files. Games without moves are left
    out. Those with the same moves and the same end are one: two of the accounts may have
    played each other, and nothing else could tell them apart in the book."""
    step = lru_cache(maxsize=CACHED_MOVES)(_step)
    played: set[Game] = set()
    for game in games:
        if not game.standard or not game.moves:
            continue
        position = START
        steps: list[_Step] = []
        for number, written in enumerate(game.moves, start=1):
            found = step(position, written)
            if found is None:
                raise UnreadableGame(f"Half-move {number} cannot be read: {written}")
            steps.append(found)
            position = found.key
        moves = tuple(found.san for found in steps)
        keys = tuple(found.key for found in steps)
        played.add(Game(moves, game.result, _ending(game, moves, keys), keys))
    return sorted(played)


def _ending(game: RawGame, moves: Sequence[str], keys: Sequence[Key]) -> Ending:
    """What the last position shows is surer than what the site says. Lichess has one word
    for all the draws but stalemate: which one it was is found here."""
    if moves[-1].endswith("#"):
        return Ending.CHECKMATE
    if game.result != DRAW or game.ending not in (Ending.UNKNOWN, Ending.AGREEMENT):
        return game.ending
    board = board_of(keys[-1])
    if board.is_stalemate():
        return Ending.STALEMATE
    if board.is_insufficient_material():
        return Ending.MATERIAL
    if (START, *keys).count(keys[-1]) >= 3:
        return Ending.REPETITION
    if _quiet(moves) >= 100:
        return Ending.FIFTY_MOVES
    return game.ending


def _quiet(moves: Sequence[str]) -> int:
    """The half-moves at the end without a capture or a move of a pawn."""
    count = 0
    for san in reversed(moves):
        if "x" in san or san[0].islower():
            break
        count += 1
    return count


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
    return _Step(san, key_of(board))
