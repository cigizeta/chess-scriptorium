import chess
import pytest

from chess_scriptorium.keys import Key, key_of
from chess_scriptorium.openings import (
    HEADER,
    Heading,
    Line,
    heading_of,
    index,
    parse_lines,
    read_lines,
    remains_of,
)


@pytest.fixture(scope="module")
def lines() -> list[Line]:
    return read_lines()


def rows(*texts: str) -> list[Line]:
    return parse_lines("\n".join([HEADER, *texts]) + "\n")


@pytest.mark.parametrize(
    ("name", "heading"),
    [
        ("Italian Game", ("Italian Game",)),
        ("French Defense: Exchange Variation", ("French Defense", "Exchange Variation")),
        ("A: B, C", ("A", "B", "C")),
        ("A: B, C, D", ("A", "B", "C")),
        ("A, B", ("A",)),
        ("A, B: C", ("A", "C")),
    ],
)
def test_headings(name: str, heading: Heading) -> None:
    assert heading_of(name) == heading


def test_a_row() -> None:
    (line,) = rows("B01\tInvented Defense\t1. e4 d5 2. exd5")
    assert (line.eco, line.name, line.plies) == ("B01", "Invented Defense", 3)
    assert line.remains.pieces == 31


def test_when_no_name_can_follow() -> None:
    openings = index(rows("C20\tOne\t1. e4 e5", "C44\tTwo\t1. e4 e5 2. Nf3 Nc6"))
    board = chess.Board()
    assert openings.may_follow(remains_of(board))
    # The knights can go back, and the pawns still move.
    for move in ("Nf3", "Nf6"):
        board.push_san(move)
    assert openings.may_follow(remains_of(board))
    # The pawn on a2 has moved, and in no named position it has.
    board.push_san("a3")
    assert not openings.may_follow(remains_of(board))


def test_a_name_may_always_follow_on_the_way_to_it(lines: list[Line]) -> None:
    openings = index(lines)
    assert all(openings.may_follow(line.remains) for line in lines)
    assert openings.may_follow(remains_of(chess.Board()))


def test_another_file_is_refused() -> None:
    with pytest.raises(ValueError):
        parse_lines("something else\n")


def test_the_first_of_two_names_wins() -> None:
    openings = index(rows("A01\tOne\t1. d4 d5 2. c4", "A02\tTwo\t1. c4 d5 2. d4"))
    assert list(openings.names.values()) == ["One"]


def test_a_heading_takes_the_code_of_its_shortest_line() -> None:
    openings = index(
        rows("A05\tOne: Long\t1. e4 e5 2. Nf3", "C20\tOne\t1. e4 e5", "B00\tTwo\t1. e4")
    )
    ranks = openings.ranks
    assert ranks[("One",)].eco == "C20"
    assert ranks[("One", "Long")].eco == "A05"
    assert sorted(ranks, key=lambda heading: ranks[heading]) == [
        ("One", "Long"),
        ("Two",),
        ("One",),
    ]


def test_every_first_move_has_a_name(lines: list[Line]) -> None:
    """So every position but the starting one has a chapter."""
    names = index(lines).names
    board = chess.Board()
    for move in list(board.legal_moves):
        board.push(move)
        assert key_of(board) in names, move.uci()
        board.pop()
    assert key_of(board) not in names


def test_no_position_has_two_names(lines: list[Line]) -> None:
    """The first would win: this says whether it ever matters."""
    names: dict[Key, set[str]] = {}
    for line in lines:
        names.setdefault(line.key, set()).add(line.name)
    assert [found for found in names.values() if len(found) > 1] == []
