import chess
import pytest

from chess_scriptorium.keys import (
    START,
    InvalidNoteName,
    Key,
    encoded,
    key_from_note_name,
    key_of,
    note_name,
)

KINGS = Key("4k3/8/8/8/8/8/8/4K3 w - -")
KINGS_ENCODED = "grvtglzyf44c6obphaxtqlzyf42ewmzao4qc2ibn"


def after(*moves: str) -> chess.Board:
    board = chess.Board()
    for move in moves:
        board.push_san(move)
    return board


def named(text: str) -> str:
    """The name of a note, had it this text for its FEN."""
    return note_name(Key(text))


def test_the_starting_position() -> None:
    assert key_of(chess.Board()) == START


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


def test_the_name_written_out() -> None:
    # The programs that write notes must find the same one.
    assert encoded(KINGS) == KINGS_ENCODED
    assert note_name(KINGS) == f"{KINGS_ENCODED}.md"
    assert key_from_note_name(f"{KINGS_ENCODED}.md") == KINGS


@pytest.mark.parametrize("key", [START, KINGS, key_of(after("e4", "a6", "e5", "d5"))])
def test_a_name_and_back(key: Key) -> None:
    assert key_from_note_name(note_name(key)) == key


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("4k3/8/8/8/8/8/8/N3K3 w - -", "4k3/8/8/8/8/8/8/n3K3 w - -"),
        ("r3k2r/8/8/8/8/8/8/R3K2R w KQ -", "r3k2r/8/8/8/8/8/8/R3K2R w kq -"),
    ],
)
def test_names_differ_also_without_capitals(one: str, other: str) -> None:
    assert one.lower() == other.lower()
    assert named(one).lower() != named(other).lower()
    assert key_from_note_name(named(one)) == one
    assert key_from_note_name(named(other)) == other


@pytest.mark.parametrize(
    "name",
    [
        "README.md",
        ".md",
        KINGS_ENCODED,
        f"{KINGS_ENCODED}.txt",
        f"{KINGS_ENCODED.upper()}.md",
        f"{KINGS_ENCODED}=.md",
        f"{encoded(START)}====.md",
        # The same FEN, but with a last bit that should be 0.
        f"{encoded(START)[:-1]}r.md",
        # The names before Base32, and one of them in Base32.
        "4k3-8-8-8-8-8-8-4K3_w_-_-.md",
        named("4k3-8-8-8-8-8-8-4K3_w_-_-"),
        named("not a position"),
        # With the counters.
        named(f"{KINGS} 0 1"),
        # Nine pawns on a rank.
        named(START.replace("PPPPPPPP", "PPPPPPPPP")),
        # No kings.
        named("8/8/8/8/8/8/8/8 w - -"),
        # En passant with nobody to capture.
        named("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3"),
        # A right to castle without its rook.
        named("4k3/8/8/8/8/8/8/4K3 w K -"),
        # Castling in another order.
        named(START.replace("KQkq", "kqKQ")),
    ],
)
def test_invalid_names(name: str) -> None:
    with pytest.raises(InvalidNoteName):
        key_from_note_name(name)


def test_the_last_letter_that_the_wrong_bit_changes() -> None:
    assert encoded(START).endswith("q")
