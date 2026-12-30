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
from chess_scriptorium.keys import InvalidNoteName, note_name
from chess_scriptorium.notes import NotesError, NotesRepository
from chess_scriptorium.openings import Line, Openings, index, read_lines
from chess_scriptorium.paths import main_paths, positions

DATA = Path(__file__).resolve().parent.parent / "data"


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="chess-scriptorium.py", description="Turns notes on chess positions into a book."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    toc = commands.add_parser("toc", help="print the table of contents")
    toc.add_argument("repository", type=Path, help="the clone of the notes' repository")
    toc.add_argument(
        "--masters",
        type=Path,
        action="append",
        default=[],
        metavar="FILE.pgn",
        help="master games, for the main paths; may be repeated",
    )
    toc.add_argument("--branch", default="main", help="the notes' branch (default: main)")
    options = parser.parse_args(arguments)
    # Windows would use another encoding when the output goes to a file.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    try:
        print_contents(NotesRepository(options.repository, options.branch), options.masters)
    except (NotesError, InvalidNoteName, DownloadError, UnreadableGame, OSError) as error:
        _say(f"Stopped. {error}")
        return 1
    return 0


def print_contents(repository: NotesRepository, masters: Sequence[Path]) -> None:
    for path in masters:
        if not path.is_file():
            raise FileNotFoundError(f"No such file: {path}")
    keys = repository.keys()
    accounts = repository.accounts()
    _say(f"{len(keys)} notes. The latest commit is of {repository.date()}.")

    _say("Downloading the new games...")
    own = count_whole(read_files(download(accounts, DATA / "games", datetime.now(UTC))))

    lines = read_lines()
    openings = index(lines)
    master_counts = _count_masters(masters, lines, openings)

    played = positions(own)
    published = [key for key in keys if key in played]
    sys.stdout.write(render(build(main_paths(published, master_counts, own), openings)))
    sys.stdout.flush()

    left_out = sorted(note_name(key) for key in keys if key not in played)
    if left_out:
        _say(f"\nLeft out, being in no finished game: {len(left_out)}")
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
