from xml.etree import ElementTree

import chess

from chess_scriptorium.boards import draw, mix
from chess_scriptorium.settings import Palette


def mark(board: chess.Board) -> tuple[str | None, int]:
    """The color and the height of what says who is to move: the last thing drawn."""
    drawn = ElementTree.fromstring(draw(board, Palette()))
    last = list(drawn)[-1]
    return last.get("fill"), int(last.get("y", ""))


def test_who_is_to_move() -> None:
    board = chess.Board()
    white, low = mark(board)
    board.push_san("e4")
    black, high = mark(board)
    assert (white, black) == ("#ffffff", "#000000")
    assert low > 300
    assert high < 100


def test_the_same_position_is_the_same_drawing() -> None:
    assert draw(chess.Board(), Palette()) == draw(chess.Board(), Palette())


def test_mixed_colors() -> None:
    assert mix("#ffffff", "#000000", 0) == "#ffffff"
    assert mix("#ffffff", "#000000", 1) == "#000000"
    assert mix("#000000", "#ff8040", 0.5) == "#804020"
