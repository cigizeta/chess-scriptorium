"""The notes, from their repository, which has nothing else that matters here.

They are read through Git, never from the files on disk: only what is committed counts,
and exactly as it was committed, since Git can change the line ends of the files on disk.
"""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from chess_scriptorium.keys import InvalidNoteName, Key, board_of, key_from_note_name
from chess_scriptorium.moves import Part, WrongMoves, read_text

FOLDER = "notes"

FENCE = "---"
FEN_FIELD = "fen:"


class NotesError(Exception):
    """The notes' repository is not as expected."""


class WrongNote(ValueError):
    """A note's file that is not in the format."""


@dataclass(frozen=True)
class Note:
    key: Key
    text: tuple[Part, ...]


@dataclass(frozen=True)
class _File:
    name: str
    object_id: str


@dataclass(frozen=True)
class _NoteFile:
    key: Key
    file: _File


@dataclass(frozen=True)
class NotesRepository:
    """The commit checked out, whatever branch or tag it is. Changes not committed do
    not count."""

    path: Path

    def notes(self) -> list[Note]:
        """All of them. Whatever is not a note, or not in the format, is an error:
        skipped, it would never be noticed. The error lists all that is wrong, so that
        it can be put right at once."""
        found: list[_NoteFile] = []
        wrong: list[str] = []
        for file in self._files():
            try:
                found.append(_NoteFile(key_from_note_name(file.name), file))
            except InvalidNoteName as error:
                wrong.append(f"  {error}")
        notes: list[Note] = []
        contents = self._contents([note.file for note in found])
        for note, content in zip(found, contents, strict=True):
            try:
                notes.append(read_note(note.key, content))
            except WrongNote as error:
                # The whole FEN, counters too, to be pasted into other programs.
                fen = board_of(note.key).fen(en_passant="legal")
                wrong.append(f"  {fen}\n    {error}\n    {FOLDER}/{note.file.name}")
        if wrong:
            raise NotesError("\n".join([f"Wrong, among the notes: {len(wrong)}", *wrong]))
        return notes

    def latest_commit(self) -> str:
        """Its day, so that an old clone is noticed."""
        return self._git("log", "-1", "--format=%cs", "HEAD").decode("utf-8").strip()

    def _files(self) -> list[_File]:
        listed = self._git("ls-tree", "-z", f"HEAD:{FOLDER}").decode("utf-8", errors="replace")
        files: list[_File] = []
        for entry in listed.split("\0"):
            if not entry:
                continue
            about, name = entry.split("\t", 1)
            _, kind, object_id = about.split(" ")
            if kind != "blob":
                raise NotesError(f"Not a file, among the notes: {name}")
            files.append(_File(name, object_id))
        return files

    def _contents(self, files: list[_File]) -> list[bytes]:
        """All by one process: one for each note would be slow on Windows."""
        asked = "".join(f"{file.object_id}\n" for file in files)
        answer = self._git("cat-file", "--batch", given=asked.encode("ascii"))
        contents: list[bytes] = []
        start = 0
        for file in files:
            # "<object> blob <size>", then the content and a line end.
            end = answer.index(b"\n", start)
            about = answer[start:end].split(b" ")
            if len(about) != 3:
                raise NotesError(f"Git does not have the content of {file.name}")
            size = int(about[2])
            contents.append(answer[end + 1 : end + 1 + size])
            start = end + 1 + size + 1
        return contents

    def _git(self, *arguments: str, given: bytes = b"") -> bytes:
        done = subprocess.run(
            ["git", "-C", str(self.path), *arguments],
            input=given,
            capture_output=True,
            check=False,
        )
        if done.returncode != 0:
            reason = done.stderr.decode("utf-8", errors="replace").strip()
            raise NotesError(f"The notes' repository cannot be read: {reason}")
        return done.stdout


def read_note(key: Key, content: bytes) -> Note:
    """The key is the one in the file's name."""
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise WrongNote("not UTF-8") from error
    if "\r" in text:
        raise WrongNote("lines that do not end with a line feed alone")
    lines = text.split("\n")
    if lines[0] != FENCE or FENCE not in lines[1:]:
        raise WrongNote(f'no header between two lines "{FENCE}"')
    end = lines.index(FENCE, 1)
    header = lines[1:end]
    # An indented one belongs to another field.
    fens = [line for line in header if line.startswith(FEN_FIELD)]
    if len(fens) != 1:
        raise WrongNote(f'{len(fens)} lines "{FEN_FIELD}" in the header, not one')
    if fens[0] != f"{FEN_FIELD} {key}":
        raise WrongNote(f'the header\'s "{FEN_FIELD}" is not the FEN in the name')
    written = [number for number, line in enumerate(lines) if number > end and line.strip()]
    if not written:
        raise WrongNote("no text")
    first = written[0]
    body = "\n".join(lines[first : written[-1] + 1])
    try:
        return Note(key, read_text(body, board_of(key)))
    except WrongMoves as error:
        line = first + body.count("\n", 0, error.start) + 1
        raise WrongNote(f"line {line}: {error.reason}") from error
