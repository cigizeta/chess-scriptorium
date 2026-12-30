import chess

from chess_scriptorium.contents import build, last_moves, render
from chess_scriptorium.counts import RawGame, count_whole
from chess_scriptorium.keys import START, Key, key_of
from chess_scriptorium.openings import HEADER, index, parse_lines
from chess_scriptorium.paths import MainPath, main_paths

OPENINGS = index(
    parse_lines(
        "\n".join(
            [
                HEADER,
                "A40\tQueen's Pawn\t1. d4",
                "B00\tKing's Pawn\t1. e4",
                "C00\tInvented Defense\t1. e4 e6",
                "C01\tInvented Defense: Quiet Variation\t1. e4 e6 2. d3",
                "C02\tInvented Defense: Quiet Variation, Slow Line\t1. e4 e6 2. d3 d6",
                "C03\tInvented Defense: Sharp Variation, Fast Line\t1. e4 e6 2. d4",
            ]
        )
    )
)


def after(moves: str) -> Key:
    board = chess.Board()
    for move in moves.split():
        board.push_san(move)
    return key_of(board)


def paths(*games: str) -> list[MainPath]:
    """A note after the last move of each game."""
    own = count_whole([RawGame(tuple(game.split()), True) for game in games])
    return main_paths([after(game) for game in games], {}, own)


def test_the_whole_table() -> None:
    notes = paths(
        "", "d4", "e4", "e4 e6", "e4 e6 a3", "e4 e6 d3", "e4 e6 d3 d6", "e4 e6 d4 d5"
    )
    assert render(build(notes, OPENINGS)) == """\
- The starting position

Queen's Pawn
  - Queen's Pawn, after 1. d4

King's Pawn
  - King's Pawn, after 1. e4

Invented Defense
  - Invented Defense, after 1...e6
  - Invented Defense, after 2. a3
  Quiet Variation
    - Invented Defense: Quiet Variation, after 2. d3
    Slow Line
      - Invented Defense: Quiet Variation, Slow Line, after 2...d6
  Sharp Variation
    Fast Line
      - Invented Defense: Sharp Variation, Fast Line, after 2...d5
"""


def test_no_note_on_the_starting_position() -> None:
    contents = build(paths("d4"), OPENINGS)
    assert contents.start is None
    assert render(contents) == "Queen's Pawn\n  - Queen's Pawn, after 1. d4\n"


def test_equal_titles_show_more_moves() -> None:
    (chapter,) = build(paths("d4 a6 c4", "d4 h6 c4", "d4 h6 c3"), OPENINGS).chapters
    assert [entry.title for entry in chapter.entries] == [
        "Queen's Pawn, after 2. c3",
        "Queen's Pawn, after 1...h6 2. c4",
        "Queen's Pawn, after 1...a6 2. c4",
    ]


def test_the_last_moves() -> None:
    (path,) = paths("e4 e6 d4 d5")
    assert path.key != START
    assert [last_moves(path, count) for count in (1, 2, 3, 4, 9)] == [
        "2...d5",
        "2. d4 d5",
        "1...e6 2. d4 d5",
        "1. e4 e6 2. d4 d5",
        "1. e4 e6 2. d4 d5",
    ]
