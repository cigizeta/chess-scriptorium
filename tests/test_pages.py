import re
from pathlib import Path

import pytest

from chess_scriptorium.contents import build
from chess_scriptorium.keys import START, Key, encoded
from chess_scriptorium.links import find_links
from chess_scriptorium.openings import index, read_lines
from chess_scriptorium.pages import DISCLAIMER, make_book, write_files
from chess_scriptorium.paths import main_paths
from chess_scriptorium.sample import Sample, read_sample

SAMPLE = Path(__file__).resolve().parent.parent / "sample"
FOUR_KNIGHTS = Key("r1bqkb1r/pppp1ppp/2n2n2/4p3/2P5/2N2N2/PP1PPPPP/R1BQKB1R w KQkq -")


@pytest.fixture(scope="module")
def sample() -> Sample:
    return read_sample(SAMPLE)


@pytest.fixture(scope="module")
def files(sample: Sample) -> dict[str, str]:
    """The whole sample book."""
    paths = main_paths([note.key for note in sample.notes], {}, sample.games)
    links = find_links([path.key for path in paths], sample.games)
    book = make_book(build(paths, index(read_lines())), sample.notes, paths, links)
    written = write_files(book, sample.settings, "Some words.\n")
    return {file.name: file.text for file in written}


def test_the_files_in_their_order(files: dict[str, str]) -> None:
    settings = files["_quarto.yml"]
    order = ["index.md", "start.md", "chapter-2.md", "chapter-3.md", "credits.md"]
    assert re.findall(r"^    - (\S+\.md)$", settings, re.MULTILINE) == order
    assert files["chapter-2.md"].startswith("# 2\u2002English Opening\n")
    assert files["chapter-3.md"].startswith("# 3\u2002French Defense\n")


def test_without_the_starting_position_the_openings_begin_at_1(sample: Sample) -> None:
    notes = [note for note in sample.notes if note.key != START]
    paths = main_paths([note.key for note in notes], {}, sample.games)
    links = find_links([path.key for path in paths], sample.games)
    book = make_book(build(paths, index(read_lines())), notes, paths, links)
    written = {file.name: file.text for file in write_files(book, sample.settings, None)}
    assert "start.md" not in written
    assert written["chapter-1.md"].startswith("# 1\u2002English Opening\n")


def test_a_board_for_each_note(sample: Sample, files: dict[str, str]) -> None:
    boards = {name for name in files if name.startswith("boards/")}
    assert boards == {f"boards/{encoded(note.key)}.svg" for note in sample.notes}


def test_every_link_leads_somewhere(files: dict[str, str]) -> None:
    text = "".join(text for name, text in files.items() if name.endswith(".md"))
    labels = re.findall(r'#label\("([^"]+)"\)', text)
    assert len(labels) == len(set(labels))
    targets = set(re.findall(r'"((?:note|division)-[a-z0-9-]+)"(?!\))', text))
    # After a label's bracket too: a link's own bracket closes a row, with a comma.
    targets |= set(re.findall(r', "((?:note|division)-[a-z0-9-]+)"\),', text))
    assert targets
    assert targets <= set(labels)


def test_the_levels(files: dict[str, str]) -> None:
    chapter = files["chapter-2.md"]
    section = '#heading(level: 2, "2.1\u2002King\'s English Variation") #label("division-2-1")'
    subsection = '#heading(level: 3, "2.1.1\u2002Two Knights Variation") #label("division-2-1-1")'
    note = '#heading(level: 4, "English Opening: King\'s English Variation, Two Knights Variation'
    assert chapter.index('"Sections"') < chapter.index(section) < chapter.index('"Subsections"')
    assert chapter.index('"Subsections"') < chapter.index(subsection) < chapter.index(note)


def test_short_titles_in_the_lists(files: dict[str, str]) -> None:
    # In the lists of a section and of a chapter.
    assert '("after 1...e5", "note-' in files["chapter-2.md"]
    assert '("after 1...e6", "note-' in files["chapter-3.md"]
    # In full above the note itself.
    assert '"English Opening: King\'s English Variation, after 1...e5") #label(' in files["chapter-2.md"]


def test_both_ways_to_a_transposition(files: dict[str, str]) -> None:
    chapter = files["chapter-2.md"]
    own =chapter[chapter.index(f'#label("note-{encoded(FOUR_KNIGHTS)}")') :]
    related = own[own.index('"Reached from"') :].split("\n)", 1)[0]
    assert related.count('"note-') == 2


def test_equal_titles_are_longer(files: dict[str, str]) -> None:
    assert "after 5. Bd3 Bd6" in files["chapter-3.md"]
    assert "after 5. Bg5 Bd6" in files["chapter-3.md"]


def test_the_introduction(files: dict[str, str]) -> None:
    assert files["index.md"] == f"# Introduction\n\nSome words.\n\n{DISCLAIMER}\n"


def test_the_starting_position(files: dict[str, str]) -> None:
    assert files["start.md"].startswith("# 1\u2002The starting position\n")
    assert f'#label("note-{encoded(START)}")' in files["start.md"]
