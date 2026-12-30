"""The user's finished games, from Lichess and Chess.com, kept on the computer.

One request at a time, as both sites ask. Any failure stops everything: a book is
never made from an incomplete list.
"""

import http.client
import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

from chess_scriptorium.own_games import CHESSCOM_SUFFIX, LICHESS_SUFFIX
from chess_scriptorium.settings import Accounts

Fetch = Callable[[str], bytes]
"""Gives what is at an address, or raises DownloadError."""

LICHESS = "https://lichess.org/api/games/user"
CHESSCOM = "https://api.chess.com/pub/player"
TIMEOUT_SECONDS = 120

LIVE = "ultraBullet,bullet,blitz,rapid,classical"
SETTLED_AFTER = timedelta(days=1)
"""No live game lasts longer: those begun before are all finished."""

MONTH = re.compile(r"/games/(\d{4})/(\d{2})$")


class DownloadError(Exception):
    """A site did not give the games."""


def fetch(url: str) -> bytes:
    headers = {"User-Agent": "chess-scriptorium"}
    if url.startswith(LICHESS):
        # Otherwise it sends PGN.
        headers["Accept"] = "application/x-ndjson"
    request = urllib.request.Request(url, headers=headers)
    site = request.host
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            content: bytes = response.read()
            return content
    except urllib.error.HTTPError as error:
        raise DownloadError(f"{site} answered {error.code} {error.reason}") from error
    except (OSError, http.client.HTTPException) as error:
        raise DownloadError(f"{site}: the download failed ({error})") from error


def download(accounts: Accounts, folder: Path, now: datetime, get: Fetch = fetch) -> list[Path]:
    """Asks for the new games, and returns the files with all of them.

    No game is in two files.
    """
    files: list[Path] = []
    for name in accounts.lichess:
        files.extend(_lichess(name, folder / "lichess" / name, now, get))
    for name in accounts.chesscom:
        files.extend(_chesscom(name, folder / "chesscom" / name, get))
    return files


def _lichess(name: str, folder: Path, now: datetime, get: Fetch) -> list[Path]:
    """The live games begun more than a day ago are kept for good, in files named
    by the moment they reach. The later ones are asked for again each time, and so
    are all the correspondence games: one can end long after it began.
    """

    def games(kinds: str, **limits: int) -> bytes:
        query: dict[str, str | int] = {"perfType": kinds, "ongoing": "false"}
        query.update(limits)
        return get(f"{LICHESS}/{name}?{urlencode(query, safe=',')}")

    settled = folder / "settled"
    recent = folder / f"recent{LICHESS_SUFFIX}"
    correspondence = folder / f"correspondence{LICHESS_SUFFIX}"
    reached = max((int(path.stem) for path in settled.glob(f"*{LICHESS_SUFFIX}")), default=None)
    limit = _milliseconds(now - SETTLED_AFTER)
    # A new file only when it has at least a day of games, or there would be too many.
    if reached is None or limit - reached >= _span(SETTLED_AFTER):
        since = {} if reached is None else {"since": reached + 1}
        _write(settled / f"{limit}{LICHESS_SUFFIX}", games(LIVE, until=limit, **since))
        reached = limit
    _write(recent, games(LIVE, since=reached + 1))
    _write(correspondence, games("correspondence"))
    return [*sorted(settled.glob(f"*{LICHESS_SUFFIX}")), recent, correspondence]


def _chesscom(name: str, folder: Path, get: Fetch) -> list[Path]:
    """One file for each month, that of the games' end.

    The last two we have are asked for again: they may have been incomplete, since
    the site's own pages can be a day late.
    """
    kept = sorted(path.stem for path in folder.glob(f"*{CHESSCOM_SUFFIX}"))
    complete = set(kept[:-2])
    for year, month in _months(get(f"{CHESSCOM}/{name}/games/archives")):
        if f"{year}-{month}" not in complete:
            content = get(f"{CHESSCOM}/{name}/games/{year}/{month}")
            _write(folder / f"{year}-{month}{CHESSCOM_SUFFIX}", content)
    return sorted(folder.glob(f"*{CHESSCOM_SUFFIX}"))


def _months(content: bytes) -> list[tuple[str, str]]:
    """Year and month of each archive the site lists, the oldest first.

    In this order, so that after a failure the last two kept are still the only
    ones that may be incomplete.
    """
    try:
        archives = json.loads(content)["archives"]
        months = [MONTH.search(address) for address in archives]
    except (ValueError, KeyError, TypeError) as error:
        raise DownloadError("Chess.com's list of months cannot be read") from error
    found = [(month[1], month[2]) for month in months if month]
    if len(found) != len(months):
        raise DownloadError("Chess.com's list of months has an unknown address")
    return sorted(found)


def _write(path: Path, content: bytes) -> None:
    """Written beside and then renamed: never half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    partial.write_bytes(content)
    os.replace(partial, path)


def _milliseconds(moment: datetime) -> int:
    return int(moment.timestamp() * 1000)


def _span(duration: timedelta) -> int:
    return duration // timedelta(milliseconds=1)
