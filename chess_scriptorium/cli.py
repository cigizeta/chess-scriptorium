"""The command line."""

import argparse
import io
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from chess_scriptorium.download import DownloadError, download
from chess_scriptorium.games import Game, UnreadableGame, play
from chess_scriptorium.notes import Note, NotesError, NotesRepository
from chess_scriptorium.openings import index, read_lines
from chess_scriptorium.own_games import UnknownFormat, read_own
from chess_scriptorium.pages import make_book
from chess_scriptorium.sample import read_sample
from chess_scriptorium.settings import BookSettings, Settings, SettingsError, read_settings
from chess_scriptorium.site import SiteError, check_empty, make_site, write_site

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SAMPLE = ROOT / "sample"


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="chess-scriptorium.py",
        description="Turns games and notes on chess positions into an encyclopedia of openings.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, about in (
        ("site", "make the website from your games and notes"),
        ("sample", "make one from invented games and notes, to see how it looks"),
    ):
        command = commands.add_parser(name, help=about)
        command.add_argument("folder", type=Path, help="where to write it: new, or empty")
    given = parser.parse_args(arguments)
    folder: Path = given.folder
    # Windows would use another encoding when the output goes to a file.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    try:
        # Before the downloads, which can take long.
        check_empty(folder)
        if given.command == "site":
            _site(read_settings(ROOT), folder)
        else:
            sample = read_sample(SAMPLE)
            _make(sample.games, sample.notes, sample.settings, folder)
    except (
        SettingsError,
        NotesError,
        DownloadError,
        UnknownFormat,
        UnreadableGame,
        SiteError,
        OSError,
    ) as error:
        _say(f"Stopped. {error}")
        return 1
    return 0


def _site(settings: Settings, folder: Path) -> None:
    if settings.book is None:
        raise SettingsError("The settings have no [book]: see settings.example.toml")
    repository = NotesRepository(settings.notes)
    notes = repository.notes()
    _say(f"{len(notes)} notes. The latest commit is of {repository.latest_commit()}.")
    _say("Downloading the new games...")
    files = download(settings.accounts, DATA / "games", datetime.now(UTC))
    _make(play(read_own(files, settings.finished_since)), notes, settings.book, folder)


def _make(
    games: Sequence[Game], notes: Sequence[Note], settings: BookSettings, folder: Path
) -> None:
    book = make_book(games, notes, index(read_lines()))
    _say(
        f"{len(games)} finished games. In the book, being long enough and annotated to the "
        f"end: {len(book.games)}"
    )
    if not book.games:
        raise SiteError("No game is in the book: there is nothing to write")
    published = {note.key for note in book.notes}
    left_out = sorted(note.key for note in notes if note.key not in published)
    if left_out:
        _say(f"Notes left out, being on positions of no game in the book: {len(left_out)}")
        for key in left_out:
            _say(f"  {key}")
    write_site(make_site(book, settings), folder)
    _say(f"Written: {(folder / 'index.html').as_posix()}")


def _say(text: str) -> None:
    print(text, file=sys.stderr, flush=True)
