import subprocess
from pathlib import Path

import pytest

from chess_scriptorium.keys import InvalidNoteName
from chess_scriptorium.notes import NotesError, NotesRepository

WHITE_KNIGHT = "4k3-8-8-8-8-8-8-N3K3_w_-_-.md"
BLACK_KNIGHT = "4k3-8-8-8-8-8-8-n3K3_w_-_-.md"


def git(folder: Path, *arguments: str, given: str = "") -> str:
    identity = ["-c", "user.name=Nobody", "-c", "user.email=nobody@example.invalid"]
    done = subprocess.run(
        ["git", "-C", str(folder), *identity, *arguments],
        input=given.encode(),
        capture_output=True,
        check=True,
    )
    return done.stdout.decode().strip()


def commit(folder: Path, names: list[str], branch: str) -> None:
    """Made without files on disk, where Windows would join names that differ only in
    capitals."""
    note = git(folder, "hash-object", "-w", "--stdin", given="An invented note.\n")
    notes = git(folder, "mktree", given="".join(f"100644 blob {note}\t{name}\n" for name in names))
    root = git(folder, "mktree", given=f"040000 tree {notes}\tnotes\n")
    made = git(folder, "commit-tree", root, "-m", "Invented")
    git(folder, "update-ref", f"refs/heads/{branch}", made)


def repository(folder: Path, names: list[str]) -> NotesRepository:
    git(folder, "init", "--quiet", "--initial-branch=one")
    commit(folder, names, "one")
    return NotesRepository(folder)


def test_names_that_differ_only_in_capitals(tmp_path: Path) -> None:
    notes = repository(tmp_path, [WHITE_KNIGHT, BLACK_KNIGHT])
    assert sorted(notes.keys()) == ["4k3/8/8/8/8/8/8/N3K3 w - -", "4k3/8/8/8/8/8/8/n3K3 w - -"]
    assert len(notes.latest_commit()) == len("2000-01-01")


def test_a_wrong_name_stops(tmp_path: Path) -> None:
    with pytest.raises(InvalidNoteName):
        repository(tmp_path, [WHITE_KNIGHT, "something.md"]).keys()


def test_what_is_checked_out_is_read(tmp_path: Path) -> None:
    notes = repository(tmp_path, [WHITE_KNIGHT])
    commit(tmp_path, [WHITE_KNIGHT, BLACK_KNIGHT], "two")
    assert len(notes.keys()) == 1
    git(tmp_path, "symbolic-ref", "HEAD", "refs/heads/two")
    assert len(notes.keys()) == 2


def test_no_notes_stops(tmp_path: Path) -> None:
    git(tmp_path, "init", "--quiet")
    with pytest.raises(NotesError):
        NotesRepository(tmp_path).keys()
