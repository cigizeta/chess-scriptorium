"""The book as the files of a Quarto book: one for each chapter, and the boards.

Markdown is only the frame, a title for each file: the rest is Typst's code, which calls the
functions of template/before-body.typ.
"""

import json
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass

from chess_scriptorium.boards import draw
from chess_scriptorium.contents import Contents, Division, Entry
from chess_scriptorium.keys import Key, board_of, encoded
from chess_scriptorium.links import Links
from chess_scriptorium.notes import Note
from chess_scriptorium.openings import Heading
from chess_scriptorium.paths import MainPath
from chess_scriptorium.settings import BookSettings
from chess_scriptorium.typeset import quoted, text_code

INTRODUCTION = "index.md"
"""Quarto wants this name for the first file."""
START = "start.md"
CREDITS = "credits.md"

BELOW = {1: "Sections", 2: "Subsections"}
"""What a heading of each level lists, besides its notes."""

DISCLAIMER = (
    "The titles of the notes and the numbers of the moves follow the most common path to each "
    "position. There may be others: many positions can be reached in more than one way."
)


@dataclass(frozen=True)
class File:
    name: str
    """Its path in the folder of the book."""
    text: str


@dataclass(frozen=True)
class Book:
    contents: Contents
    notes: Mapping[Key, Note]
    paths: Mapping[Key, MainPath]
    links: Links


def make_book(
    contents: Contents, notes: Sequence[Note], paths: Sequence[MainPath], links: Links
) -> Book:
    return Book(
        contents, {note.key: note for note in notes}, {path.key: path for path in paths}, links
    )


def write_files(book: Book, settings: BookSettings, introduction: str | None) -> list[File]:
    """All but what is the same for every book. The introduction is the user's text."""
    writer = _Writer(book)
    # The starting position is a chapter as the others, the first, when it has a note.
    first = 2 if book.contents.start else 1
    chapters = [
        File(INTRODUCTION, _introduction(introduction)),
        *([File(START, writer.start(book.contents.start))] if book.contents.start else []),
        *(
            File(f"chapter-{number}.md", writer.chapter(chapter, str(number)))
            for number, chapter in enumerate(book.contents.chapters, start=first)
        ),
        File(CREDITS, _credits(settings)),
    ]
    boards = [
        File(_board_file(key), draw(board_of(key), settings.palette)) for key in book.paths
    ]
    return [
        File("_quarto.yml", _quarto(settings, [chapter.name for chapter in chapters])),
        File("palette.typ", _palette(settings)),
        *chapters,
        *boards,
    ]


def _board_file(key: Key) -> str:
    return f"boards/{encoded(key)}.svg"


def _label(key: Key) -> str:
    return f"note-{encoded(key)}"


def _typst(code: str) -> str:
    return f"```{{=typst}}\n{code}\n```\n"


class _Writer:
    def __init__(self, book: Book) -> None:
        self._book = book
        contents = book.contents
        entries = [contents.start] if contents.start else []
        for chapter in contents.chapters:
            entries.extend(_entries(chapter))
        self._titles = {entry.key: entry.title for entry in entries}

    def start(self, entry: Entry) -> str:
        # Its title is a chapter's, so that it is in the book's table of contents.
        code = f"#metadata(none) #label({quoted(_label(entry.key))})\n{self._body(entry.key)}"
        return f"# {_numbered('1', entry.title)}\n\n{_typst(code)}"

    def chapter(self, chapter: Division, number: str) -> str:
        code = "\n\n".join(self._division(chapter, number, (chapter.title,)))
        return f"# {_numbered(number, chapter.title)}\n\n{_typst(code)}"

    def _division(self, division: Division, number: str, heading: Heading) -> Iterator[str]:
        """The page of links after the title, then what they lead to. The heading is the
        division's, with those above it."""
        level = len(heading)
        inner = [(f"{number}.{i}", below) for i, below in enumerate(division.divisions, start=1)]
        if division.entries:
            rows = [_row(_short(entry.title, heading), _label(entry.key)) for entry in division.entries]
            yield _call("listing", [quoted("Notes"), *rows])
        if inner:
            rows = [
                _row(_numbered(name, below.title), _division_label(name)) for name, below in inner
            ]
            yield _call("listing", [quoted(BELOW[level]), *rows])
        for entry in division.entries:
            yield f"{_heading(entry.title, _label(entry.key), level + 1)}\n{self._body(entry.key)}"
        for name, below in inner:
            yield _heading(_numbered(name, below.title),_division_label(name), level + 1)
            yield from self._division(below, name, (*heading, below.title))

    def _body(self, key: Key) -> str:
        """What is under a note's title."""
        links = self._book.links
        ply = len(self._book.paths[key].moves)
        return "\n".join(
            [
                f"#board({quoted(_board_file(key))}, {quoted(key)})",
                text_code(self._book.notes[key].text, ply),
                *self._related("Reached from", links.reached_from.get(key, ())),
                *self._related("Leads to", links.leads_to.get(key, ())),
            ]
        )

    def _related(self, title: str, others: Sequence[Key]) -> Iterator[str]:
        if others:
            rows = [_row(self._titles[key], _label(key)) for key in others]
            yield _call("related", [quoted(title), *rows])


def _entries(division: Division) -> Iterator[Entry]:
    yield from division.entries
    for below in division.divisions:
        yield from _entries(below)


def _numbered(number: str, title: str) -> str:
    """The number is part of the title, so that it is wherever the title is."""
    return f"{number}\u2002{title}"


def _division_label(number: str) -> str:
    return f"division-{number.replace('.', '-')}"


def _short(title: str, heading: Heading) -> str:
    """A note's title in the list of its own heading, without what that already says."""
    chapter, *rest = heading
    said = f"{chapter}: {', '.join(rest)}" if rest else chapter
    # Not all begin so: an opening's name can have a part that no heading shows.
    return title.removeprefix(f"{said}, ")


def _row(title: str, label: str) -> str:
    return f"({quoted(title)}, {quoted(label)})"


def _call(function: str, arguments: Sequence[str]) -> str:
    return f"#{function}(\n{''.join(f'  {argument},\n' for argument in arguments)})"


def _heading(title: str, label: str, level: int) -> str:
    return f"#heading(level: {level}, {quoted(title)}) #label({quoted(label)})"


def _introduction(text: str | None) -> str:
    written = f"{text.strip()}\n\n" if text else ""
    return f"# Introduction\n\n{written}{DISCLAIMER}\n"


def _credits(settings: BookSettings) -> str:
    lines = [
        "# Credits",
        "This book was made with Chess Scriptorium.",
        "The names of the openings are those of "
        "[Lichess](https://github.com/lichess-org/chess-openings), in the public domain (CC0).",
        "The boards are drawn by [python-chess](https://github.com/niklasf/python-chess), with the "
        "pieces of Colin M.L. Burnett.",
        *([settings.license] if settings.license else []),
    ]
    return "\n\n".join(lines) + "\n"


def _palette(settings: BookSettings) -> str:
    colors = settings.palette
    cover = quoted(cover_file(settings)) if settings.cover else "none"
    return (
        f"#let paper = rgb({quoted(colors.paper)})\n"
        f"#let ink = rgb({quoted(colors.text)})\n"
        f"#let accent = rgb({quoted(colors.accent)})\n"
        f"#let cover-file = {cover}\n"
    )


def cover_file(settings: BookSettings) -> str:
    """The name of the cover's copy in the folder of the book."""
    return f"cover{settings.cover.suffix.lower()}" if settings.cover else ""


def _quarto(settings: BookSettings, chapters: Sequence[str]) -> str:
    # A string of JSON's is one of YAML's too.
    def text(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    subtitle = f"  subtitle: {text(settings.subtitle)}\n" if settings.subtitle else ""
    listed = "".join(f"    - {name}\n" for name in chapters)
    return f"""project:
  type: book
  output-dir: _book
lang: {text(settings.language)}
number-sections: false
book:
  title: {text(settings.title)}
{subtitle}  author: {text(settings.author)}
  output-file: book
  chapters:
{listed}format:
  typst:
    toc: true
    toc-depth: 1
    number-sections: false
    include-in-header: in-header.typ
    include-before-body: before-body.typ
    template-partials:
      - typst-show.typ
"""
