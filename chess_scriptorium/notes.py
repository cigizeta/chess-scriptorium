"""The notes, from their repository, which has nothing else that matters here.

They are read through Git, never from the files on disk: only what is committed counts,
and exactly as it was committed, since Git can change the line ends of the files on disk.
"""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from chess_scriptorium.keys import Key, key_from_note_name

FOLDER = "notes"

FENCE = "---"
FEN_FIELD = "fen:"


class NotesError(Exception):
    """The notes' repository is not as expected."""


@dataclass(frozen=True)
class _File:
    name: str
    object_id: str


@dataclass(frozen=True)
class NotesRepository:
    """The commit checked out, whatever branch or tag it is. Changes not committed do
    not count."""

    path: Path

    def keys(self) -> list[Key]:
        """Of all the notes. Whatever is not a note, or not in the format, is an error:
        skipped, it would never be noticed."""
        files = self._files()
        keys = [key_from_note_name(file.name) for file in files]
        for file, key, content in zip(files, keys, self._contents(files), strict=True):
            _check(file.name, key, content)
        return keys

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


def _check(name: str, key: Key, content: bytes) -> None:
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise NotesError(f"Not UTF-8: {name}") from error
    if "\r" in text:
        raise NotesError(f"Lines that do not end with a line feed alone: {name}")
    lines = text.split("\n")
    if lines[0] != FENCE or FENCE not in lines[1:]:
        raise NotesError(f'No header between two lines "{FENCE}": {name}')
    header = lines[1 : lines.index(FENCE, 1)]
    # An indented one belongs to another field.
    fens = [line for line in header if line.startswith(FEN_FIELD)]
    if len(fens) != 1:
        raise NotesError(f'{len(fens)} lines "{FEN_FIELD}" in the header, not one: {name}')
    if fens[0] != f"{FEN_FIELD} {key}":
        raise NotesError(f'The header\'s "{FEN_FIELD}" is not the FEN in the name, {key}: {name}')
