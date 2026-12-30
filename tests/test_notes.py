import subprocess
from pathlib import Path

import pytest

from chess_scriptorium.keys import InvalidNoteName
from chess_scriptorium.notes import Accounts, NotesError, NotesRepository, parse_accounts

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


def repository(folder: Path, names: list[str], branch: str = "main") -> NotesRepository:
    """Made without files on disk, where Windows would join names that differ only in
    capitals."""
    git(folder, "init", "--quiet")
    note = git(folder, "hash-object", "-w", "--stdin", given="An invented note.\n")
    settings = git(
        folder, "hash-object", "-w", "--stdin", given='[accounts]\nlichess = ["Nobody"]\n'
    )
    notes = git(folder, "mktree", given="".join(f"100644 blob {note}\t{name}\n" for name in names))
    root = git(
        folder,
        "mktree",
        given=f"040000 tree {notes}\tnotes\n100644 blob {settings}\tbook.toml\n",
    )
    commit = git(folder, "commit-tree", root, "-m", "Invented")
    git(folder, "update-ref", f"refs/heads/{branch}", commit)
    return NotesRepository(folder, branch)


def test_names_that_differ_only_in_capitals(tmp_path: Path) -> None:
    keys = repository(tmp_path, [WHITE_KNIGHT, BLACK_KNIGHT]).keys()
    assert sorted(keys) == ["4k3/8/8/8/8/8/8/N3K3 w - -", "4k3/8/8/8/8/8/8/n3K3 w - -"]


def test_settings_and_date(tmp_path: Path) -> None:
    notes = repository(tmp_path, [WHITE_KNIGHT], "other")
    assert notes.accounts() == Accounts(("nobody",), ())
    assert len(notes.date()) == len("2000-01-01")


def test_a_wrong_name_stops(tmp_path: Path) -> None:
    with pytest.raises(InvalidNoteName):
        repository(tmp_path, [WHITE_KNIGHT, "something.md"]).keys()


def test_a_missing_branch_stops(tmp_path: Path) -> None:
    repository(tmp_path, [WHITE_KNIGHT])
    with pytest.raises(NotesError):
        NotesRepository(tmp_path, "missing").keys()


def test_accounts() -> None:
    text = '[accounts]\nlichess = ["One", "one"]\nchesscom = ["two_2", "th-ree"]\n'
    assert parse_accounts(text) == Accounts(("one",), ("two_2", "th-ree"))


@pytest.mark.parametrize(
    "text",
    [
        "",
        "[accounts]",
        "accounts",
        '[accounts]\nlichess = "one"',
        '[accounts]\nlichess = ["../one"]',
        "[accounts]\nlichess = [1]",
    ],
)
def test_wrong_accounts(text: str) -> None:
    with pytest.raises(NotesError):
        parse_accounts(text)
