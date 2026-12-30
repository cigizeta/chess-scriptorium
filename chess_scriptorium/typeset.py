"""The text of a note as HTML.

Not as Markdown: what the author typed is printed as it is. The style sheet keeps its spaces
and its line breaks, so nothing is added to them here.
"""

from collections.abc import Sequence
from html import escape
from typing import NamedTuple

from chess_scriptorium.moves import MoveLine, Part


class Word(NamedTuple):
    text: str
    main: bool
    """Of the line itself, not of a variation."""


def numbered(line: MoveLine, ply: int, main: bool = True) -> list[Word]:
    """With the numbers, that nobody types. The ply is how many half-moves were played
    before the line. Black's number is there only where White's is not just before."""
    words: list[Word] = []
    alone = True
    for move in line.moves:
        words.append(Word(f"{number_before(ply, alone)}{move.san}{move.annotation}", main))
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


def number_before(ply: int, alone: bool) -> str:
    """What is written before a move: nothing before Black's, if White's is just there."""
    if ply % 2 == 0:
        return f"{ply // 2 + 1}."
    return f"{ply // 2 + 1}..." if alone else ""


def text_html(text: Sequence[Part], ply: int) -> str:
    return "".join(_part(part, ply) for part in text)


def _part(part: Part, ply: int) -> str:
    if isinstance(part, MoveLine):
        return " ".join(
            f'<b class="move">{escape(word.text)}</b>'
            if word.main
            else f'<span class="move">{escape(word.text)}</span>'
            for word in numbered(part, ply)
        )
    return escape(part.text)
