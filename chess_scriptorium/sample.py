"""The sample book: invented notes and games, to see how a book looks without one's own."""

from dataclasses import dataclass
from pathlib import Path

from chess_scriptorium.counts import Counts, count_whole, read_files
from chess_scriptorium.keys import Key, board_of, key_of
from chess_scriptorium.notes import FEN_FIELD, Note, NotesError, WrongNote, read_note
from chess_scriptorium.settings import BookSettings, parse_book_settings


@dataclass(frozen=True)
class Sample:
    notes: list[Note]
    games: Counts
    settings: BookSettings


def read_sample(folder: Path) -> Sample:
    settings = (folder / "book.toml").read_text(encoding="utf-8")
    return Sample(
        [_read(path) for path in sorted((folder / "notes").glob("*.md"))],
        count_whole(read_files([folder / "games.pgn"])),
        parse_book_settings(settings, folder),
    )


def _read(path: Path) -> Note:
    """The files have names that say what they are for: the position is only in the
    header, unlike in a repository of notes."""
    # Git may have changed the line ends on disk.
    text = path.read_text(encoding="utf-8")
    fens = [line for line in text.split("\n") if line.startswith(FEN_FIELD)]
    key = Key(fens[0].removeprefix(FEN_FIELD).strip()) if fens else Key("")
    try:
        if not board_of(key).is_valid() or key_of(board_of(key)) != key:
            raise WrongNote("not a position as a note writes it")
        return read_note(key, text.encode("utf-8"))
    except ValueError as error:
        raise NotesError(f"{path.name}: {error}") from error
