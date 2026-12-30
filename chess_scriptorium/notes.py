"""The notes, from their repository, which has nothing else that matters here.

They are read through Git, never from the files on disk: Windows ignores upper and
lower case in names, and there "N" and "n" are different pieces.
"""

import subprocess
from dataclasses import dataclass
from pathlib import Path

from chess_scriptorium.keys import Key, key_from_note_name

BRANCH = "refs/heads/main"
FOLDER = "notes"


class NotesError(Exception):
    """The notes' repository is not as expected."""


@dataclass(frozen=True)
class NotesRepository:
    """What is committed to the local branch main, and nothing else."""

    path: Path

    def keys(self) -> list[Key]:
        names = self._git("ls-tree", "--name-only", "-z", f"{BRANCH}:{FOLDER}")
        return [key_from_note_name(name) for name in names.split("\0") if name]

    def latest_commit(self) -> str:
        """The day of the latest commit, so that an old clone is noticed."""
        return self._git("log", "-1", "--format=%cs", BRANCH).strip()

    def _git(self, *arguments: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(self.path), *arguments], capture_output=True, check=False
        )
        if done.returncode != 0:
            reason = done.stderr.decode("utf-8", errors="replace").strip()
            raise NotesError(f"The notes' repository cannot be read: {reason}")
        return done.stdout.decode("utf-8")
