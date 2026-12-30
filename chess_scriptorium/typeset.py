"""The text of a note as Typst's code.

Not as Markdown: what the author typed is printed as it is, and in Typst's code it is all
in strings, where no character means anything.
"""

import re
from collections.abc import Iterator, Sequence
from typing import NamedTuple

from chess_scriptorium.moves import MoveLine, Part

ESCAPES = str.maketrans(
    {
        "\\": "\\\\",
        '"': '\\"',
        "\t": "\u00a0" * 4,
        # These two mean something to Quarto even inside Typst's code: the end of the
        # code, and the beginning of a shortcode.
        "`": "\\u{60}",
        "{": "\\u{7b}",
    }
)
SPACES = re.compile(r" {2,}")


class Word(NamedTuple):
    text: str
    main: bool
    """Of the line itself, not of a variation."""


def quoted(text: str) -> str:
    """A string of Typst's, on one line."""
    if "\n" in text:
        raise ValueError("A line break in a string")
    # Spaces in a row would be printed as one.
    kept = SPACES.sub(lambda found: "\u00a0" * len(found[0]), text)
    return f'"{kept.translate(ESCAPES)}"'


def numbered(line: MoveLine, ply: int, main: bool = True) -> list[Word]:
    """With the numbers, that nobody types. The ply is how many half-moves were played
    before the line. Black's number is there only where White's is not just before."""
    words: list[Word] = []
    alone = True
    for move in line.moves:
        words.append(Word(f"{_number(ply, alone)}{move.san}{move.annotation}", main))
        alone = False
        for variation in move.variations:
            inner = numbered(variation, ply, main=False)
            inner[0] = Word(f"({inner[0].text}", False)
            inner[-1] = Word(f"{inner[-1].text})", False)
            words.extend(inner)
            alone = True
        ply += 1
    if line.evaluation is not None:
        words.append(Word(line.evaluation, main))
    return words


def _number(ply: int, alone: bool) -> str:
    if ply % 2 == 0:
        return f"{ply // 2 + 1}."
    return f"{ply // 2 + 1}..." if alone else ""


def text_code(text: Sequence[Part], ply: int) -> str:
    """A call of the template's function for a note's text."""
    arguments = "".join(f"  {argument},\n" for argument in _arguments(text, ply))
    return f"#note-text(\n{arguments})"


def _arguments(text: Sequence[Part], ply: int) -> Iterator[str]:
    for part in text:
        if isinstance(part, MoveLine):
            for i, word in enumerate(numbered(part, ply)):
                if i > 0:
                    yield '" "'
                yield f"{'main-move' if word.main else 'side-move'}({quoted(word.text)})"
        else:
            for i, line in enumerate(part.text.split("\n")):
                if i > 0:
                    yield "linebreak()"
                if line:
                    yield quoted(line)
