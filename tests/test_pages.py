import posixpath
import re
from dataclasses import replace
from html import escape
from pathlib import Path

import pytest

from chess_scriptorium.games import Game, play, read_file
from chess_scriptorium.keys import START, Key, encoded
from chess_scriptorium.openings import index, read_lines
from chess_scriptorium.pages import Book, make_book
from chess_scriptorium.sample import Sample, read_sample
from chess_scriptorium.settings import SettingsError
from chess_scriptorium.site import SiteError, make_site, write_site
from chess_scriptorium.tables import DEPTH

SAMPLE = Path(__file__).resolve().parent.parent / "sample"
BEYOND = Key("3rnnk1/ppq2pp1/2pbb2p/3p4/3P4/2PBBN1P/PPQ2PP1/4RNK1 w - -")
ROW_END = Key("r1b1n1k1/ppqn1pp1/2pb3p/3p4/3P4/2PB1N1P/PP3PP1/R1BQ1NK1 w - -")
FOUR_KNIGHTS = Key("r1bqkb1r/pppp1ppp/2n2n2/4p3/2P5/2N2N2/PP1PPPPP/R1BQKB1R w KQkq -")


@pytest.fixture(scope="module")
def sample() -> Sample:
    return read_sample(SAMPLE)


@pytest.fixture(scope="module")
def book(sample: Sample) -> Book:
    return make_book(sample.games, sample.notes, index(read_lines()))


@pytest.fixture(scope="module")
def site(book: Book, sample: Sample) -> dict[str, str]:
    return {
        name: content.decode("utf-8") for name, content in make_site(book, sample.settings).items()
    }


def page_of(key: Key) -> str:
    return f"notes/{encoded(key)}.html"


def moves_in(html: str) -> list[str]:
    """Without their numbers and links."""
    found = re.findall(r'<span class="move">(.*?)</span>', html)
    return [re.sub(r"^\d+\.+", "", re.sub(r"<[^>]+>", "", move)) for move in found]


def test_every_address_leads_somewhere(site: dict[str, str]) -> None:
    checked = 0
    for name, text in site.items():
        if not name.endswith(".html"):
            continue
        for address in re.findall(r'(?:href|src)="([^"]+)"', text):
            if address.startswith("https://"):
                continue
            path, _, mark = address.partition("#")
            # Without a path it is a place in the same page.
            whole = posixpath.join(posixpath.dirname(name), path)
            target = posixpath.normpath(whole) if path else name
            assert target in site, f"{name}: {address}"
            assert not mark or f'id="{mark}"' in site[target], f"{name}: {address}"
            checked += 1
    assert checked > 100


def test_a_page_for_each_note_and_each_code(
    sample: Sample, book: Book, site: dict[str, str]
) -> None:
    notes = {name for name in site if name.startswith("notes/")}
    assert notes == {page_of(note.key) for note in sample.notes}
    codes = {f"codes/{code.name.lower()}.html" for code in book.codes}
    assert {name for name in site if name.endswith(".html")} == notes | codes | {"index.html"}
    # All but the one that is too short.
    assert [game for game in sample.games if game not in book.games] == [
        game for game in sample.games if len(game.moves) <= DEPTH
    ]
    assert len(book.games) == len(sample.games) - 1 == 8


def test_every_note_is_reached_by_an_underlined_move(
    sample: Sample, site: dict[str, str]
) -> None:
    linked = set(re.findall(r'<a class="note" href="\.\./([^"]+)"', "".join(site.values())))
    assert linked == {page_of(note.key) for note in sample.notes if note.key != START}
    assert f'href="{page_of(START)}"' in site["index.html"]


def test_no_move_of_a_game_is_lost_or_printed_twice(book: Book, site: dict[str, str]) -> None:
    printed_games: list[Game] = []
    for code in book.codes:
        for row in code.rows:
            if not row.games:
                continue
            page = site[f"codes/{code.name.lower()}.html"]
            (footnote,) = re.findall(rf'id="footnote-{row.number}">(.*?)</section>', page)
            found = re.findall(r"<p>(.*?)</p>", footnote)
            assert len(found) == len(row.games)
            for one, text in zip(row.games, found, strict=True):
                game = one.game
                assert tuple(moves_in(text)) == game.moves[one.start :]
                # The same moves, but perhaps in another order.
                assert sorted(row.moves) == sorted(game.moves[: one.start])
                assert row.keys[-1] == game.keys[one.start - 1]
                printed_games.append(game)
    assert sorted(printed_games) == sorted(book.games)


def test_the_results(site: dict[str, str]) -> None:
    page = site["codes/c01.html"]
    assert '<span class="result"><b>½-½</b>, agreement</span></p>' in page
    assert '<span class="result"><b>1-0</b>, timeout</span></p>' in page
    # Nobody says how this one ended.
    assert '<span class="result"><b>1-0</b></span></p>' in site["codes/c15.html"]


def footnotes(html: str) -> list[str]:
    """The numbers in the table that lead to them."""
    return re.findall(r'<sup><a href="#footnote-\d+">(\d+)</a></sup>', html)


def test_a_table(site: dict[str, str]) -> None:
    page = site["codes/c01.html"]
    assert moves_in(page.split("<table>")[0]) == ["e4", "e6", "d4", "d5", "exd5"]
    # Black's third move is in the first column, after three dots for White's.
    assert "<thead><tr><th></th><th>3</th><th>4</th>" in page
    assert '<tr id="row-1"><th>1</th><td>...<br><span class="move"><a class="note"' in page
    # One footnote for each row, though two games share the first.
    first, second, third = re.findall(r"<tr id=.*?</tr>", page)
    assert [footnotes(row) for row in (first, second, third)] == [["1"], ["2"], ["3"]]
    assert "<th>2</th><td>...<br>...</td><td>...<br>...</td>" in second
    assert "<h2>" not in page
    assert page.index("</table>") < page.index('id="footnote-1"') < page.index('id="footnote-2"')


def test_a_note_met_by_another_order_of_moves(site: dict[str, str]) -> None:
    above, table = site["codes/a28.html"].split("<table>")
    assert moves_in(above) == ["c4", "e5", "Nc3", "Nf6", "Nf3", "Nc6"]
    assert footnotes(table) == ["1", "2"]
    # One of the two games had the knights in the other order: its note is here.
    page = site["codes/a25.html"]
    assert moves_in(page) == ["c4", "e5", "Nc3", "Nc6"]
    assert "<table>" not in page
    assert '<a href="codes/a25.html">' in site["index.html"]


def test_the_way_back_from_a_note(site: dict[str, str]) -> None:
    home = '<nav><a href="../index.html">Home</a>'
    code = '<a href="../codes/c01.html">C01</a>'
    footnote = '<a href="../codes/c01.html#footnote-1">footnote 1</a>'
    assert f"{home} &rsaquo; {code} &rsaquo; {footnote}</nav>" in site[page_of(BEYOND)]
    row = '<a href="../codes/c01.html#row-1">row 1</a>'
    assert f"{home} &rsaquo; {code} &rsaquo; {row}</nav>" in site[page_of(ROW_END)]
    # Its move is the last above the table.
    above = '<a href="../codes/a28.html">A28</a>'
    assert f"{home} &rsaquo; {above}</nav>" in site[page_of(FOUR_KNIGHTS)]
    # The starting position is in no table.
    assert f"{home}</nav>" in site[page_of(START)]


def test_the_notes_are_numbered_through_the_book(site: dict[str, str]) -> None:
    notes = [text for name, text in site.items() if name.startswith("notes/")]
    numbers = [int(n) for text in notes for n in re.findall(r"<h1>Note (\d+)</h1>", text)]
    assert sorted(numbers) == list(range(1, len(notes) + 1))
    assert "<h1>Note 1</h1>" in site[page_of(START)]


def test_the_contents(site: dict[str, str]) -> None:
    page = site["index.html"]
    # An opening is only a heading. A variation has all its codes.
    assert '<div class="entry opening"><span>French Defense</span></div>' in page
    codes = '<a href="codes/a25.html">A25</a>, <a href="codes/a28.html">A28</a>'
    name = escape("King's English Variation")
    dots = '<span class="dots"></span>'
    assert f'<span>{name}</span>{dots}<span class="codes">{codes}</span>' in page
    # No table is left out.
    tables = {name for name in site if name.startswith("codes/")}
    assert tables == set(re.findall(r'href="(codes/[^"]+)"', page))
    assert page.index("<h3>A</h3>") < page.index("<h3>C</h3>")


def test_the_links_of_the_author(book: Book, sample: Sample, site: dict[str, str]) -> None:
    with_links = [name for name, text in site.items() if 'class="site-links"' in text]
    assert with_links == ["index.html"]
    assert '<a href="https://www.example.org">Author</a>' in site["index.html"]
    without = make_site(book, replace(sample.settings, links=()))
    assert b'class="site-links"' not in without["index.html"]


def test_what_the_author_typed_is_never_html(site: dict[str, str]) -> None:
    characters = next(text for text in site.values() if "Every character is printed" in text)
    assert "&lt; &gt; ~ ^ |" in characters
    assert "  two spaces before this line, and three   inside it;\n- a hyphen" in characters


def test_the_games_are_anonymous(sample: Sample, tmp_path: Path) -> None:
    named = tmp_path / "games.pgn"
    moves = next(" ".join(game.moves) for game in sample.games if BEYOND in game.keys)
    named.write_text(
        '[Event "Someone\'s event"]\n[Site "https://example.org/abcd"]\n[Date "2020.01.02"]\n'
        f'[White "Somebody"]\n[Black "Anybody"]\n[Result "1-0"]\n\n{moves} 1-0\n',
        encoding="utf-8",
    )
    book = make_book(play(read_file(named)), sample.notes, index(read_lines()))
    assert len(book.games) == 1
    pages = b"".join(make_site(book, sample.settings).values()).decode("utf-8")
    for secret in ("Someone", "example.org/abcd", "2020.01.02", "Somebody", "Anybody"):
        assert secret not in pages


def test_the_same_input_gives_the_same_site(sample: Sample, site: dict[str, str]) -> None:
    again = make_book(sample.games[::-1], sample.notes, index(read_lines()))
    assert {
        name: content.decode("utf-8") for name, content in make_site(again, sample.settings).items()
    } == site


def test_the_list_of_the_files(site: dict[str, str]) -> None:
    assert site["files.txt"].splitlines() == sorted(site)


def test_names_that_windows_tells_apart(site: dict[str, str]) -> None:
    assert len({name.lower() for name in site}) == len(site)


def test_writing(tmp_path: Path) -> None:
    folder = tmp_path / "new"
    write_site({"one.html": b"1", "two/three.html": b"2"}, folder)
    assert (folder / "two" / "three.html").read_bytes() == b"2"
    with pytest.raises(SiteError):
        write_site({"one.html": b"1"}, folder)
    with pytest.raises(SiteError):
        write_site({"one.html": b"1"}, folder / "one.html")


def test_a_cover_that_is_not_there(book: Book, sample: Sample, tmp_path: Path) -> None:
    cover = tmp_path / "cover.PNG"
    settings = replace(sample.settings, cover=cover)
    with pytest.raises(SettingsError):
        make_site(book, settings)
    cover.write_bytes(b"an image")
    site = make_site(book, settings)
    assert site["cover.png"] == b"an image"
    assert b'src="cover.png"' in site["index.html"]
