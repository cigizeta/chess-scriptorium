import chess
import pytest

from chess_scriptorium.keys import InvalidNoteName, key_from_note_name, key_of, note_name

START = "rnbqkbnr-pppppppp-8-8-8-8-PPPPPPPP-RNBQKBNR_w_KQkq_-.md"


def after(*moves: str) -> chess.Board:
    board = chess.Board()
    for move in moves:
        board.push_san(move)
    return board


def test_the_starting_position() -> None:
    assert key_of(chess.Board()) == "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -"
    assert note_name(key_of(chess.Board())) == START
    assert key_from_note_name(START) == key_of(chess.Board())


def test_en_passant_only_when_a_pawn_can_capture() -> None:
    assert key_of(after("e4")).endswith(" b KQkq -")
    assert key_of(after("e4", "a6", "e5", "d5")).endswith(" w KQkq d6")


def test_no_en_passant_when_the_pawn_is_pinned() -> None:
    along_the_file = chess.Board("4r1k1/3p4/8/4P3/8/8/8/4K3 b - - 0 1")
    along_the_file.push_san("d5")
    assert key_of(along_the_file).endswith(" w - -")
    # Here the capture would take both pawns off the king's rank.
    along_the_rank = chess.Board("6k1/3p4/8/r3P2K/8/8/8/8 b - - 0 1")
    along_the_rank.push_san("d5")
    assert key_of(along_the_rank).endswith(" w - -")


def test_castling_rights_tell_positions_apart() -> None:
    moved = after("Nf3", "Nf6", "Rg1", "Rg8", "Rh1", "Rh8")
    still = after("Nf3", "Nf6")
    assert moved.board_fen() == still.board_fen()
    assert key_of(moved) != key_of(still)


def test_names_that_differ_only_in_capitals() -> None:
    white = key_from_note_name("4k3-8-8-8-8-8-8-N3K3_w_-_-.md")
    black = key_from_note_name("4k3-8-8-8-8-8-8-n3K3_w_-_-.md")
    assert white != black


def test_a_name_and_back() -> None:
    key = key_of(after("e4", "a6", "e5", "d5"))
    assert key_from_note_name(note_name(key)) == key


@pytest.mark.parametrize(
    "name",
    [
        "README.md",
        START.removesuffix(".md"),
        START.replace("_-.md", "_-_0_1.md"),
        # Nine pawns on a rank.
        START.replace("PPPPPPPP", "PPPPPPPPP"),
        # No kings.
        "8-8-8-8-8-8-8-8_w_-_-.md",
        # En passant with nobody to capture.
        "rnbqkbnr-pppppppp-8-8-4P3-8-PPPP1PPP-RNBQKBNR_b_KQkq_e3.md",
        # A right to castle without its rook.
        "4k3-8-8-8-8-8-8-4K3_w_K_-.md",
    ],
)
def test_invalid_names(name: str) -> None:
    with pytest.raises(InvalidNoteName):
        key_from_note_name(name)
