"""The command line."""

import argparse
import io
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from chess_scriptorium.contents import Contents, build, render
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
from chess_scriptorium.keys import Key
from chess_scriptorium.links import find_links
from chess_scriptorium.notes import Note, NotesError, NotesRepository
from chess_scriptorium.openings import Line, Openings, index, read_lines
from chess_scriptorium.own_games import UnknownFormat, read_own
from chess_scriptorium.pages import make_book, write_files
from chess_scriptorium.paths import MainPath, main_paths, positions
from chess_scriptorium.pdf import PdfError, make_pdf, read_introduction
from chess_scriptorium.sample import read_sample
from chess_scriptorium.settings import BookSettings, Settings, SettingsError, read_settings

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SAMPLE = ROOT / "sample"


@dataclass(frozen=True)
class _Ordered:
    """The notes to be published, in their places."""

    notes: list[Note]
    paths: list[MainPath]
    contents: Contents
    games: Counts


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="chess-scriptorium.py", description="Turns notes on chess positions into a book."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("toc", help="print the table of contents")
    commands.add_parser("pdf", help="make the book as a PDF")
    commands.add_parser("sample", help="make a PDF of invented notes, to see how a book looks")
    command = parser.parse_args(arguments).command
    # Windows would use another encoding when the output goes to a file.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    try:
        if command == "toc":
            print_contents(read_settings(ROOT))
        elif command == "pdf":
            write_pdf(read_settings(ROOT))
        else:
            write_sample()
    except (
        SettingsError,
        NotesError,
        DownloadError,
        UnknownFormat,
        UnreadableGame,
        PdfError,
        OSError,
    ) as error:
        _say(f"Stopped. {error}")
        return 1
    return 0


def print_contents(settings: Settings) -> None:
    sys.stdout.write(render(_order(settings).contents))
    sys.stdout.flush()


def write_pdf(settings: Settings) -> None:
    # Before the downloads, which can take long.
    if settings.book is None:
        raise SettingsError("The settings have no [book]: see settings.example.toml")
    ordered = _order(settings)
    if not ordered.notes:
        raise NotesError("No note to print: none is on a position of a finished game that counts")
    _make(ordered, settings.book, DATA / "book")


def write_sample() -> None:
    sample = read_sample(SAMPLE)
    openings = index(read_lines())
    paths = main_paths([note.key for note in sample.notes], {}, sample.games)
    ordered = _Ordered(sample.notes, paths, build(paths, openings), sample.games)
    _make(ordered, sample.settings, DATA / "sample")


def _make(ordered: _Ordered, settings: BookSettings, folder: Path) -> None:
    introduction = read_introduction(settings)
    links = find_links([path.key for path in ordered.paths], ordered.games)
    book = make_book(ordered.contents, ordered.notes, ordered.paths, links)
    _say("Making the PDF...")
    made = make_pdf(write_files(book, settings, introduction), settings, folder)
    _say(f"Written: {made.relative_to(ROOT).as_posix()}")


def _order(settings: Settings) -> _Ordered:
    """Says, on the standard error, which notes are left out."""
    if not all(path.is_file() for path in settings.masters):
        raise SettingsError("A file of master games named in the settings does not exist")
    repository = NotesRepository(settings.notes)
    notes = repository.notes()
    _say(f"{len(notes)} notes. The latest commit is of {repository.latest_commit()}.")

    _say("Downloading the new games...")
    files = download(settings.accounts, DATA / "games", datetime.now(UTC))
    own = count_whole(read_own(files, settings.finished_since))

    lines = read_lines()
    openings = index(lines)
    masters = _count_masters(settings.masters, lines, openings)

    # Without games, not even the starting position was played.
    played = positions(own) if own else frozenset[Key]()
    left_out = sorted(note.key for note in notes if note.key not in played)
    if left_out:
        _say(f"Left out, being in no finished game that counts: {len(left_out)}")
        for key in left_out:
            _say(f"  {key}")

    published = [note for note in notes if note.key in played]
    paths = main_paths([note.key for note in published], masters, own)
    return _Ordered(published, paths, build(paths, openings), own)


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
