"""What comes from the notes' repository: the notes' names and the book's settings.

All is read through Git, never from the files on disk: Windows ignores upper and
lower case in names, and there "N" and "n" are different pieces.
"""

import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path

from chess_scriptorium.keys import Key, key_from_note_name

FOLDER = "notes"
SETTINGS = "book.toml"


class NotesError(Exception):
    """The notes' repository is not as expected."""


@dataclass(frozen=True)
class Accounts:
    """Whose games count."""

    lichess: tuple[str, ...]
    chesscom: tuple[str, ...]


@dataclass(frozen=True)
class NotesRepository:
    path: Path
    branch: str

    def keys(self) -> list[Key]:
        names = self._git("ls-tree", "--name-only", "-z", self._object(FOLDER))
        return [key_from_note_name(name) for name in names.split("\0") if name]

    def date(self) -> str:
        """The day of the latest commit, so that an old clone is noticed."""
        return self._git("log", "-1", "--format=%cs", f"refs/heads/{self.branch}").strip()

    def accounts(self) -> Accounts:
        return parse_accounts(self._git("show", self._object(SETTINGS)))

    def _object(self, path: str) -> str:
        return f"refs/heads/{self.branch}:{path}"

    def _git(self, *arguments: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(self.path), *arguments], capture_output=True, check=False
        )
        if done.returncode != 0:
            reason = done.stderr.decode("utf-8", errors="replace").strip()
            raise NotesError(f"The notes' repository cannot be read: {reason}")
        return done.stdout.decode("utf-8")


def parse_accounts(text: str) -> Accounts:
    try:
        settings = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise NotesError(f"{SETTINGS}: {error}") from error
    table = settings.get("accounts")
    if not isinstance(table, dict):
        raise NotesError(f"{SETTINGS} has no [accounts]")
    accounts = Accounts(_names(table.get("lichess", [])), _names(table.get("chesscom", [])))
    if not accounts.lichess and not accounts.chesscom:
        raise NotesError(f"{SETTINGS} names no account")
    return accounts


def _names(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise NotesError(f"{SETTINGS}: accounts are written as a list, like [\"name\"]")
    names: list[str] = []
    for name in value:
        # They become part of addresses and of folders' names.
        if not isinstance(name, str) or not name.replace("-", "").replace("_", "").isalnum():
            raise NotesError(f"{SETTINGS}: an account's name is not valid")
        names.append(name.lower())
    return tuple(dict.fromkeys(names))
