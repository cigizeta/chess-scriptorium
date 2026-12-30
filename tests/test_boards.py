from xml.etree import ElementTree

import chess

from chess_scriptorium.boards import BOARD, draw, mix, shared_files
from chess_scriptorium.settings import Palette


def mark(board: chess.Board) -> tuple[str | None, int]:
    """The color and the height of what says who is to move: the last thing drawn."""
    last = list(ElementTree.fromstring(draw(board, "")))[-1]
    return last.get("fill"), int(last.get("y", ""))


def test_who_is_to_move() -> None:
    board = chess.Board()
    white, low = mark(board)
    board.push_san("e4")
    black, high = mark(board)
    assert (white, black) == ("#ffffff", "#000000")
    assert low > 300
    assert high < 100


def test_a_board_refers_to_the_shared_files() -> None:
    drawn = ElementTree.fromstring(draw(chess.Board(), ""))
    named = {image.get("href") for image in drawn if image.tag.endswith("image")}
    assert named == set(shared_files(Palette()))


def test_the_place_of_a_piece() -> None:
    board = chess.Board("4k3/8/8/8/8/8/8/K7 w - - 0 1")
    drawn = draw(board, "../")
    # The first square is at the bottom left.
    assert '<image href="../pieces/wk.svg" x="17" y="332"' in drawn
    assert '<image href="../pieces/bk.svg" x="197" y="17"' in drawn


def test_the_shared_files_are_drawings() -> None:
    files = shared_files(Palette())
    assert len(files) == 13
    assert BOARD in files
    for text in files.values():
        assert ElementTree.fromstring(text).tag.endswith("svg")


def test_mixed_colors() -> None:
    assert mix("#ffffff", "#000000", 0) == "#ffffff"
    assert mix("#ffffff", "#000000", 1) == "#000000"
    assert mix("#000000", "#ff8040", 0.5) == "#804020"
