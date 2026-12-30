import chess
import pytest

from chess_scriptorium.moves import MoveLine, Prose, read_text
from chess_scriptorium.typeset import numbered, text_html


def printed(text: str, *before: str) -> str:
    board = chess.Board()
    for move in before:
        board.push_san(move)
    (line,) = read_text(text, board)
    assert isinstance(line, MoveLine)
    return " ".join(word.text for word in numbered(line, len(before)))


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("[e4 e5; Nf3 Nc6;]", "1.e4 e5 2.Nf3 Nc6"),
        ("[e4 e5; Nf3 (f4 exf4;) Nc6;]", "1.e4 e5 2.Nf3 (2.f4 exf4) 2...Nc6"),
        ("[e4 (d4) (c4) e5;]", "1.e4 (1.d4) (1.c4) 1...e5"),
        ("[e4 e5; (c5; Nf3 (Nc3 Nc6;) d6;) Nf3]", "1.e4 e5 (1...c5 2.Nf3 (2.Nc3 Nc6) 2...d6) 2.Nf3"),
        ("[e4! (d4 =) e5?!; ⩲]", "1.e4! (1.d4 =) 1...e5?! ⩲"),
        ("[=]", "="),
    ],
)
def test_the_numbers(typed: str, expected: str) -> None:
    assert printed(typed) == expected


def test_the_numbers_when_black_begins() -> None:
    assert printed("[e5; Nf3 Nc6;]", "e4") == "1...e5 2.Nf3 Nc6"
    assert printed("[exd5 Qxd5;]", "e4", "d5") == "2.exd5 Qxd5"


def test_only_the_line_itself_is_main() -> None:
    (line,) = read_text("[e4 (d4 (c4) d5;) e5;]", chess.Board())
    assert isinstance(line, MoveLine)
    assert [word.text for word in numbered(line, 0) if word.main] == ["1.e4", "1...e5"]


def test_the_text() -> None:
    assert text_html(read_text("One.\n\nTwo: [e4 (d4) e5;].", chess.Board()), 0) == (
        'One.\n\nTwo: <b class="move">1.e4</b> <span class="move">(1.d4)</span> '
        '<b class="move">1...e5</b>.'
    )


def test_what_means_something_to_html() -> None:
    assert text_html([Prose("a < b & *c*")], 0) == "a &lt; b &amp; *c*"
