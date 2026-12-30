import subprocess
from collections.abc import Mapping
from pathlib import Path

import pytest

from chess_scriptorium.keys import Key, note_name
from chess_scriptorium.moves import MoveLine, Played, Prose
from chess_scriptorium.notes import NotesError, NotesRepository

WHITE_KNIGHT = Key("4k3/8/8/8/8/8/8/N3K3 w - -")
BLACK_KNIGHT = Key("4k3/8/8/8/8/8/8/n3K3 w - -")

FEN = f"fen: {WHITE_KNIGHT}\n"


def git(folder: Path, *arguments: str, given: bytes = b"") -> str:
    identity = ["-c", "user.name=Nobody", "-c", "user.email=nobody@example.invalid"]
    done = subprocess.run(
        ["git", "-C", str(folder), *identity, *arguments],
        input=given,
        capture_output=True,
        check=True,
    )
    return done.stdout.decode("utf-8").strip()


def note(key: Key) -> bytes:
    return f"---\nfen: {key}\n---\n\nAn invented note.\n".encode()


def right(*keys: Key) -> dict[str, bytes]:
    return {note_name(key): note(key) for key in keys}


def tree(folder: Path, files: Mapping[str, bytes], subfolder: str | None = None) -> str:
    entries = [
        f"100644 blob {git(folder, 'hash-object', '-w', '--stdin', given=content)}\t{name}\n"
        for name, content in files.items()
    ]
    if subfolder is not None:
        entries.append(f"040000 tree {tree(folder, right(BLACK_KNIGHT))}\t{subfolder}\n")
    return git(folder, "mktree", given="".join(entries).encode())


def commit(
    folder: Path, files: Mapping[str, bytes], branch: str, subfolder: str | None = None
) -> None:
    """Made without files on disk, whose line ends Git could change."""
    notes = tree(folder, files, subfolder)
    root = git(folder, "mktree", given=f"040000 tree {notes}\tnotes\n".encode())
    made = git(folder, "commit-tree", root, "-m", "Invented")
    git(folder, "update-ref", f"refs/heads/{branch}", made)


def repository(
    folder: Path, files: Mapping[str, bytes], subfolder: str | None = None
) -> NotesRepository:
    git(folder, "init", "--quiet", "--initial-branch=one")
    commit(folder, files, "one", subfolder)
    return NotesRepository(folder)


def keys(repository: NotesRepository) -> list[Key]:
    return [note.key for note in repository.notes()]


def test_the_notes_are_read(tmp_path: Path) -> None:
    notes = repository(tmp_path, right(WHITE_KNIGHT, BLACK_KNIGHT))
    assert sorted(keys(notes)) == [WHITE_KNIGHT, BLACK_KNIGHT]
    assert len(notes.latest_commit()) == len("2000-01-01")


@pytest.mark.parametrize("name", ["something.md", "4k3-8-8-8-8-8-8-N3K3_w_-_-.md"])
def test_a_wrong_name_stops(tmp_path: Path, name: str) -> None:
    files = {**right(WHITE_KNIGHT), name: note(WHITE_KNIGHT)}
    with pytest.raises(NotesError, match="N3K3|something"):
        repository(tmp_path, files).notes()


def test_all_that_is_wrong_is_listed(tmp_path: Path) -> None:
    files = {
        "something.md": b"",
        note_name(WHITE_KNIGHT): note(WHITE_KNIGHT) + b"[Ke8]\n",
        note_name(BLACK_KNIGHT): b"Only text.\n",
    }
    with pytest.raises(NotesError) as caught:
        repository(tmp_path, files).notes()
    message = str(caught.value)
    assert message.startswith("Wrong, among the notes: 3\n")
    assert "something.md" in message
    assert f"  {WHITE_KNIGHT} 0 1\n    line 6: Ke8: illegal move\n" in message
    assert f"  {BLACK_KNIGHT} 0 1\n    no header" in message


@pytest.mark.parametrize("subfolder", ["more", note_name(BLACK_KNIGHT)])
def test_a_folder_stops(tmp_path: Path, subfolder: str) -> None:
    with pytest.raises(NotesError, match=subfolder):
        repository(tmp_path, right(WHITE_KNIGHT), subfolder).notes()


@pytest.mark.parametrize(
    "content",
    [
        f"---\n{FEN}---\nText.",
        f"---\n{FEN}---\n\nPerché ½ è patta.\n",
        f"---\nweight: 3\n{FEN}---\n\nText.\n",
        f"---\n{FEN}draft: true\n---\n\nText.\n",
        # Another field's, being indented.
        f"---\n{FEN}tags:\n  fen: none\n---\n\nText.\n",
        # In the text, not in the header.
        f"---\n{FEN}---\n\nAbove.\n\n---\nfen: none\n---\n",
    ],
)
def test_right_contents(tmp_path: Path, content: str) -> None:
    files = {note_name(WHITE_KNIGHT): content.encode()}
    assert keys(repository(tmp_path, files)) == [WHITE_KNIGHT]


def test_the_text_without_the_blank_lines_around_it(tmp_path: Path) -> None:
    content = f"---\n{FEN}---\n \n\n  One.\n\nTwo: [Nb3].\n\n \n".encode()
    (found,) = repository(tmp_path, {note_name(WHITE_KNIGHT): content}).notes()
    assert found.text == (
        Prose("  One.\n\nTwo: "),
        MoveLine((Played("Nb3", "", ()),), None),
        Prose("."),
    )


def test_a_wrong_move_says_its_line(tmp_path: Path) -> None:
    content = f"---\n{FEN}---\n\nOne.\nTwo: [Nb3 Ke8;].\n".encode()
    with pytest.raises(NotesError, match="line 6: Ke8: illegal move"):
        repository(tmp_path, {note_name(WHITE_KNIGHT): content}).notes()


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"Only text.\n",
        # Never closed.
        f"---\n{FEN}\nText.\n".encode(),
        # Not on the first line.
        f"\n---\n{FEN}---\n\nText.\n".encode(),
        b"---\n---\n\nText.\n",
        f"---\n---\n\n{FEN}".encode(),
        f"---\ntags:\n  {FEN}---\n\nText.\n".encode(),
        f"---\n{FEN}{FEN}---\n\nText.\n".encode(),
        note(BLACK_KNIGHT),
        f"---\nfen: {WHITE_KNIGHT} 0 1\n---\n\nText.\n".encode(),
        f"---\nfen:  {WHITE_KNIGHT}\n---\n\nText.\n".encode(),
        note(WHITE_KNIGHT).replace(b"\n", b"\r\n"),
        note(WHITE_KNIGHT) + b"\xe8\n",
        # No text.
        f"---\n{FEN}---\n".encode(),
        f"---\n{FEN}---\n\n \n".encode(),
        # A bracket without its pair.
        note(WHITE_KNIGHT) + b"[Nb3\n",
    ],
)
def test_wrong_contents_stop(tmp_path: Path, content: bytes) -> None:
    # After a right one, so that the contents are told apart.
    files = {**right(BLACK_KNIGHT), note_name(WHITE_KNIGHT): content}
    with pytest.raises(NotesError, match=note_name(WHITE_KNIGHT)):
        repository(tmp_path, files).notes()


def test_what_is_checked_out_is_read(tmp_path: Path) -> None:
    notes = repository(tmp_path, right(WHITE_KNIGHT))
    commit(tmp_path, right(WHITE_KNIGHT, BLACK_KNIGHT), "two")
    assert len(notes.notes()) == 1
    git(tmp_path, "symbolic-ref", "HEAD", "refs/heads/two")
    assert len(notes.notes()) == 2


def test_no_notes_stops(tmp_path: Path) -> None:
    git(tmp_path, "init", "--quiet")
    with pytest.raises(NotesError):
        NotesRepository(tmp_path).notes()
