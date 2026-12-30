"""The user's games, from the files as Lichess and Chess.com sent them.

They are kept as JSON, not PGN: Lichess's PGN says only when a game began, and what
counts is when it ended.
"""

import io
import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from chess_scriptorium.counts import RawGame, read_games

LICHESS_SUFFIX = ".ndjson"
CHESSCOM_SUFFIX = ".json"

UNFINISHED = ("created", "started")


class UnknownFormat(ValueError):
    """A downloaded file is not as expected."""


@dataclass(frozen=True)
class FinishedGame:
    ended: datetime
    game: RawGame


def read_own(files: Iterable[Path], since: date | None) -> Iterator[RawGame]:
    """The finished games of the usual kind that ended on that day or later.

    The day begins at midnight UTC, so that the same files give the same book on
    every computer.
    """
    for path in files:
        text = path.read_text(encoding="utf-8")
        try:
            games = _lichess(text) if path.suffix == LICHESS_SUFFIX else _chesscom(text)
            for finished in games:
                if since is None or finished.ended.date() >= since:
                    yield finished.game
        except (KeyError, TypeError, AttributeError, json.JSONDecodeError) as error:
            raise UnknownFormat(f"A file of downloaded games cannot be read: {error!r}") from error


def _lichess(text: str) -> Iterator[FinishedGame]:
    """One game on each line. Its end is that of the last move: a game resigned later
    does not say so."""
    for line in text.splitlines():
        if not line.strip():
            continue
        found: Any = json.loads(line)
        if found["variant"] == "standard" and found["status"] not in UNFINISHED:
            moves = tuple(found.get("moves", "").split())
            yield FinishedGame(_moment(found["lastMoveAt"] / 1000), RawGame(moves, True))


def _chesscom(text: str) -> Iterator[FinishedGame]:
    """One month. A game with another starting position says so in its PGN."""
    month: Any = json.loads(text)
    for found in month["games"]:
        if found["rules"] == "chess":
            for game in read_games(io.StringIO(found["pgn"])):
                if game.standard:
                    yield FinishedGame(_moment(found["end_time"]), game)


def _moment(seconds: float) -> datetime:
    return datetime.fromtimestamp(seconds, UTC)
