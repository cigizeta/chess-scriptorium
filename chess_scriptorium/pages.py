"""The pages of the site, as HTML: the contents, the tables with their footnotes, and the
notes."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from html import escape
from importlib.resources import files

import chess
from markdown_it import MarkdownIt

from chess_scriptorium.boards import draw, shared_files
from chess_scriptorium.contents import Volume, make_contents
from chess_scriptorium.games import UNKNOWN, Game
from chess_scriptorium.keys import START, Key, board_of, encoded
from chess_scriptorium.notes import Note
from chess_scriptorium.openings import Openings
from chess_scriptorium.settings import BookSettings, Palette
from chess_scriptorium.tables import (
    Code,
    Continuation,
    NotePlace,
    Row,
    choose,
    place_notes,
)
from chess_scriptorium.typeset import number_before, text_html

REPOSITORY = "https://github.com/cigizeta/chess-scriptorium"
START_TITLE = "The starting position"
SAME = "..."
"""In the place of a move that the row above has already, or that is above the table."""
LIST = "files.txt"
"""All the files of the site, itself too: who copies it elsewhere can then tell the pages
that are no longer there from files that are not the site's."""

HOW_TO_READ = (
    "The contents give the codes of each opening, where other books give the page. In the "
    "tables, White's moves are above Black's, and three dots stand for a move of the row "
    "above. In the footnotes the games go on from their row of the table to the end. A move "
    "that is underlined leads to the note on the position after it."
)


@dataclass(frozen=True)
class Book:
    games: Sequence[Game]
    """Only those that belong to it."""
    codes: Sequence[Code]
    contents: Sequence[Volume]
    notes: Sequence[Note]
    """Only those that a game reaches."""
    places: Mapping[Key, NotePlace]


def make_book(games: Sequence[Game], notes: Sequence[Note], openings: Openings) -> Book:
    keys = frozenset(note.key for note in notes)
    chosen, codes = choose(games, keys, openings)
    places = place_notes(keys, codes)
    return Book(
        chosen,
        codes,
        make_contents(codes),
        [note for note in notes if note.key in places or (note.key == START and chosen)],
        places,
    )


def make_pages(book: Book, settings: BookSettings, introduction: str | None) -> dict[str, str]:
    """All the files of the site but the cover, by their paths."""
    writer = _Writer(book, settings)
    pages = {"index.html": writer.index(introduction)}
    for code in book.codes:
        pages[_code_page(code.name)] = writer.code(code)
    for note in book.notes:
        pages[_note_page(note.key)] = writer.note(note)
    return pages | shared_files(settings.palette) | {
        "style.css": _style(settings.palette),
        # GitHub Pages would otherwise look for pages to make, which takes long.
        ".nojekyll": "",
    }


def file_list(names: Sequence[str]) -> str:
    return "".join(f"{name}\n" for name in sorted([*names, LIST]))


def cover_file(settings: BookSettings) -> str | None:
    return f"cover{settings.cover.suffix.lower()}" if settings.cover else None


def _code_page(code: str) -> str:
    return f"codes/{code.lower()}.html"


def _note_page(key: Key) -> str:
    return f"notes/{encoded(key)}.html"


def _row_id(row: int) -> str:
    return f"row-{row}"


def _footnote_id(row: int) -> str:
    return f"footnote-{row}"


def _way_to(place: NotePlace) -> list[str]:
    """The links to its code, then to its row or its footnote. The moves above the table are
    at the top of the page, and need no other link."""
    page = f"../{_code_page(place.code)}"
    links = [_link(page, place.code)]
    if place.row is not None and place.in_footnote:
        links.append(_link(f"{page}#{_footnote_id(place.row)}", f"footnote {place.row}"))
    elif place.row is not None:
        links.append(_link(f"{page}#{_row_id(place.row)}", f"row {place.row}"))
    return links


def _link(address: str, text: str, kind: str = "") -> str:
    """The text is HTML already."""
    named = f' class="{kind}"' if kind else ""
    return f'<a{named} href="{escape(address)}">{text}</a>'


class _Writer:
    def __init__(self, book: Book, settings: BookSettings) -> None:
        self._book = book
        self._settings = settings
        self._noted = frozenset(note.key for note in book.notes)

    def _page(self, title: str, body: Sequence[str], up: str, kind: str = "") -> str:
        named = f' class="{kind}"' if kind else ""
        return "\n".join(
            [
                "<!DOCTYPE html>",
                f'<html lang="{escape(self._settings.language)}">',
                "<head>",
                '<meta charset="utf-8">',
                '<meta name="viewport" content="width=device-width, initial-scale=1">',
                f"<title>{escape(title)}</title>",
                f'<link rel="stylesheet" href="{up}style.css">',
                "</head>",
                f"<body{named}>",
                *body,
                "</body>",
                "</html>",
                "",
            ]
        )

    def _inner(
        self, title: str, body: Sequence[str], kind: str = "", links: Sequence[str] = ()
    ) -> str:
        """A page in one of the folders, with the way back at the top."""
        back = " &rsaquo; ".join([_link("../index.html", "Home"), *links])
        whole = f"{title} - {self._settings.title}"
        return self._page(whole, [f"<nav>{back}</nav>", *body], "../", kind)

    def index(self, introduction: str | None) -> str:
        settings = self._settings
        cover = cover_file(settings)
        if cover:
            named = f"{settings.title}, {settings.author}"
            body = [f'<h1><img class="cover" src="{cover}" alt="{escape(named)}"></h1>']
        else:
            subtitle = [f"<p><i>{escape(settings.subtitle)}</i></p>"] if settings.subtitle else []
            body = [
                '<header class="title">',
                f"<h1>{escape(settings.title)}</h1>",
                *subtitle,
                f"<p>{escape(settings.author)}</p>",
                "</header>",
            ]
        if introduction:
            text = MarkdownIt("commonmark").render(introduction)
            body.append(f'<section class="introduction">\n{text}</section>')
        body.append(f"<p>{escape(HOW_TO_READ)}</p>")
        whole = [*self._site_links(), *body, *self._contents(), *self._credits()]
        return self._page(settings.title, whole, "")

    def _site_links(self) -> list[str]:
        """The author's links that leave the site, on the home page alone."""
        links = [_link(one.address, escape(one.name)) for one in self._settings.links]
        return ['<nav class="site-links">', *links, "</nav>"] if links else []

    def _contents(self) -> list[str]:
        lines = ['<section class="contents">', "<h2>Contents</h2>"]
        if START in self._noted:
            lines.append(f'<p class="opening">{_link(_note_page(START), START_TITLE)}</p>')
        for volume in self._book.contents:
            lines += [f"<h3>{volume.letter}</h3>", "<ul>"]
            for opening in volume.openings:
                lines.append(f"<li>{_entry(opening.name, opening.codes, 'entry opening')}")
                if opening.variations:
                    lines += [
                        "<ul>",
                        *(f"<li>{_entry(one.name, one.codes)}</li>" for one in opening.variations),
                        "</ul>",
                    ]
                lines.append("</li>")
            lines.append("</ul>")
        return [*lines, "</section>"]

    def _credits(self) -> list[str]:
        license_ = self._settings.license
        return [
            "<footer>",
            f"<p>Made with {_link(REPOSITORY, 'Chess Scriptorium')}. "
            "The names and the codes of the openings are from "
            f"the list of {_link('https://github.com/lichess-org/chess-openings', 'Lichess')}, "
            "in the public domain (CC0). The boards are drawn by "
            f"{_link('https://github.com/niklasf/python-chess', 'python-chess')}, with the "
            "pieces of Colin M.L. Burnett.</p>",
            *([f"<p>{escape(license_)}</p>"] if license_ else []),
            "</footer>",
        ]

    def code(self, code: Code) -> str:
        above = " ".join(
            self._move(san, key, number_before(ply, False))
            for ply, (san, key) in enumerate(zip(code.above, code.keys, strict=True))
        )
        shown = f"<p>{above}</p>" if above else ""
        body = [f'<div class="above"><h1>{code.name}</h1>{shown}</div>']
        if code.rows:
            body += self._table(code)
        body += [self._footnote(row) for row in code.rows if row.games]
        return self._inner(code.name, body, "table")

    def _table(self, code: Code) -> list[str]:
        first = len(code.above) // 2
        end = max((len(row.moves) + 1) // 2 for row in code.rows)
        numbers = "".join(f"<th>{column + 1}</th>" for column in range(first, end))
        lines = [
            '<div class="scroll">',
            "<table>",
            f"<thead><tr><th></th>{numbers}</tr></thead>",
            "<tbody>",
        ]
        for row in code.rows:
            cells = "".join(
                f"<td>{self._place(row, 2 * column)}<br>{self._place(row, 2 * column + 1)}</td>"
                for column in range(first, end)
            )
            lines.append(f'<tr id="{_row_id(row.number)}"><th>{row.number}</th>{cells}</tr>')
        return [*lines, "</tbody>", "</table>", "</div>"]

    def _place(self, row: Row, ply: int) -> str:
        """A half-move in a table. After the last one, if games go on from there, the number
        of the row leads to them."""
        if ply >= len(row.moves):
            return ""
        move = SAME if ply < row.same else self._move(row.moves[ply], row.keys[ply])
        if not row.games or ply < len(row.moves) - 1:
            return move
        return f"{move}<sup>{_link(f'#{_footnote_id(row.number)}', str(row.number))}</sup>"

    def _move(self, san: str, key: Key, before: str = "") -> str:
        """A link if there is a note on the position after it."""
        shown = escape(san)
        if key in self._noted:
            shown = _link(f"../{_note_page(key)}", shown, "note")
        return f'<span class="move">{before}{shown}</span>'

    def _footnote(self, row: Row) -> str:
        """The games that go on from where the row ends. Its number leads back to the row."""
        games = "".join(f"<p>{self._continuation(one, len(row.moves))}</p>" for one in row.games)
        return (
            f'<section class="footnote" id="{_footnote_id(row.number)}">'
            f"{_link(f'#{_row_id(row.number)}', str(row.number))}<div>{games}</div></section>"
        )

    def _continuation(self, one: Continuation, begin: int) -> str:
        """The numbers of the moves go on from those of the table, even if the game had more
        moves before."""
        game = one.game
        going = zip(game.moves[one.start :], game.keys[one.start :], strict=True)
        moves = [
            self._move(san, key, number_before(ply, ply == begin))
            for ply, (san, key) in enumerate(going, start=begin)
        ]
        return " ".join([*moves, *_result(game)])

    def note(self, note: Note) -> str:
        place = self._book.places.get(note.key)
        # Only the starting position has no place: it is the first note.
        title = f"Note {place.number if place else 1}"
        board: chess.Board = board_of(note.key)
        body = [
            f"<h1>{title}</h1>",
            draw(board, "../"),
            f'<div class="text">{text_html(note.text, place.ply if place else 0)}</div>',
        ]
        return self._inner(title, body, links=_way_to(place) if place else [])


def _result(game: Game) -> list[str]:
    """And how it came: a game lost on time says little about its last position."""
    if game.result == UNKNOWN:
        return []
    shown = f"<b>{game.result.replace('1/2', '½')}</b>"
    return [f'<span class="result">{shown}{f", {game.ending}" if game.ending else ""}</span>']


def _entry(name: str, codes: Sequence[str], kind: str = "entry") -> str:
    """A line of the contents. Without codes it is only a heading."""
    shown = f"<span>{escape(name)}</span>"
    if codes:
        links = ", ".join(_link(_code_page(code), code) for code in codes)
        shown += f'<span class="dots"></span><span class="codes">{links}</span>'
    return f'<div class="{kind}">{shown}</div>'


def _style(palette: Palette) -> str:
    rules = files("chess_scriptorium").joinpath("style.css").read_text(encoding="utf-8")
    return (
        f":root {{\n  --paper: {palette.paper};\n  --text: {palette.text};\n"
        f"  --accent: {palette.accent};\n}}\n\n{rules}"
    )
