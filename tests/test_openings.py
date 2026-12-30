import chess
import pytest

from chess_scriptorium.keys import Key, key_of
from chess_scriptorium.openings import HEADER, Line, index, parse_lines, read_lines, split_name


@pytest.fixture(scope="module")
def lines() -> list[Line]:
    return read_lines()


def rows(*texts: str) -> list[Line]:
    return parse_lines("\n".join([HEADER, *texts]) + "\n")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Italian Game", ("Italian Game", None)),
        ("French Defense: Exchange Variation", ("French Defense", "Exchange Variation")),
        ("A: B, C, D", ("A", "B")),
        ("A, B", ("A", None)),
        ("A, B: C", ("A", "C")),
    ],
)
def test_names(name: str, expected: tuple[str, str | None]) -> None:
    assert split_name(name) == expected


def test_a_row() -> None:
    (line,) = rows("B01\tInvented Defense\t1. e4 d5 2. exd5")
    assert (line.code, line.name) == ("B01", "Invented Defense")
    assert line.moves == ("e4", "d5", "exd5")


def test_another_file_is_refused() -> None:
    with pytest.raises(ValueError):
        parse_lines("something else\n")


def test_the_first_of_two_lines_wins() -> None:
    openings = index(rows("A01\tOne\t1. d4 d5 2. c4", "A02\tTwo\t1. c4 d5 2. d4"))
    assert [line.code for line in openings.positions.values()] == ["A01"]
    assert set(openings.lines) == {"A01", "A02"}


def test_every_first_move_has_a_code(lines: list[Line]) -> None:
    """So every game has a place."""
    positions = index(lines).positions
    board = chess.Board()
    for move in list(board.legal_moves):
        board.push(move)
        assert key_of(board) in positions, move.uci()
        board.pop()


def test_no_position_has_two_codes_or_names(lines: list[Line]) -> None:
    """The first would win: this says whether it ever matters."""
    found: dict[Key, set[tuple[str, str]]] = {}
    for line in lines:
        found.setdefault(line.key, set()).add((line.code, line.name))
    assert [names for names in found.values() if len(names) > 1] == []
