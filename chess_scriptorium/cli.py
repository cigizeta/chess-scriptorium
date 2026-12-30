"""The command line."""

import argparse
import io
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from chess_scriptorium.contents import build, render
from chess_scriptorium.counts import (
    Counts,
    UnreadableGame,
    count_named,
    count_whole,
    fingerprint,
    load,
    read_files,
    save,
)
from chess_scriptorium.download import DownloadError, download
from chess_scriptorium.keys import InvalidNoteName, Key, note_name
from chess_scriptorium.notes import NotesError, NotesRepository
from chess_scriptorium.openings import Line, Openings, index, read_lines
from chess_scriptorium.own_games import UnknownFormat, read_own
from chess_scriptorium.paths import main_paths, positions
from chess_scriptorium.settings import Settings, SettingsError, read_settings

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="chess-scriptorium.py", description="Turns notes on chess positions into a book."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("toc", help="print the table of contents")
    parser.parse_args(arguments)
    # Windows would use another encoding when the output goes to a file.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    try:
        print_contents(read_settings(ROOT))
    except (
        SettingsError,
        NotesError,
        InvalidNoteName,
        DownloadError,
        UnknownFormat,
        UnreadableGame,
        OSError,
    ) as error:
        _say(f"Stopped. {error}")
        return 1
    return 0


def print_contents(settings: Settings) -> None:
    if not all(path.is_file() for path in settings.masters):
        raise SettingsError("A file of master games named in the settings does not exist")
    repository = NotesRepository(settings.notes)
    keys = repository.keys()
    _say(f"{len(keys)} notes. The latest commit is of {repository.latest_commit()}.")

    _say("Downloading the new games...")
    files = download(settings.accounts, DATA / "games", datetime.now(UTC))
    own = count_whole(read_own(files, settings.finished_since))

    lines = read_lines()
    openings = index(lines)
    masters = _count_masters(settings.masters, lines, openings)

    # Without games, not even the starting position was played.
    played = positions(own) if own else frozenset[Key]()
    published = [key for key in keys if key in played]
    sys.stdout.write(render(build(main_paths(published, masters, own), openings)))
    sys.stdout.flush()

    left_out = sorted(note_name(key) for key in keys if key not in played)
    if left_out:
        _say(f"\nLeft out, being in no finished game that counts: {len(left_out)}")
        for name in left_out:
            _say(f"  {name}")


def _count_masters(paths: Sequence[Path], lines: list[Line], openings: Openings) -> Counts:
    if not paths:
        return {}
    mark = fingerprint(paths, lines)
    file = DATA / "masters.tsv"
    counts = load(mark, file)
    if counts is None:
        _say("Counting the master games: only this time, unless their files change...")
        counts = count_named(
            read_files(paths), openings, lambda read: _say(f"  {read:,} games read")
        )
        save(counts, mark, file)
    return counts


def _say(text: str) -> None:
    print(text, file=sys.stderr, flush=True)
