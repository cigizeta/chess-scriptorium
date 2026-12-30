import io

import pytest

from chess_scriptorium.games import (
    DRAW,
    Ending,
    RawGame,
    UnreadableGame,
    _quiet,
    play,
    read_games,
)
from chess_scriptorium.keys import START


def game(moves: str) -> RawGame:
    return RawGame(tuple(moves.split()), True)


PGN = """[Event "One"]
[Variant "Standard"]
[Result "1-0"]

1. e4 { a comment
[in two lines] } e5 (1... c5 2. Nf3 (2. c3)) 2. Nf3! $1 { [%clk 0:01:00] } 2... Nc6 1-0

[Event "A variant"]
[Variant "Atomic"]

1. e4 e5 *

[Event "Another start"]
[SetUp "1"]
[FEN "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1"]

1. e4 *

[Event "No moves"]

*

[Event "The usual start"]
[Result "1/2-1/2"]
[FEN "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"]

1. d4 1/2-1/2
"""


def test_reading_a_pgn() -> None:
    games = list(read_games(io.StringIO(PGN)))
    assert [game.standard for game in games] == [True, False, False, True, True]
    assert [game.moves for game in games if game.standard] == [
        ("e4", "e5", "Nf3", "Nc6"),
        (),
        ("d4",),
    ]


def test_playing() -> None:
    (played,) = play([game("Nf3 Nf6 Ng1 Ng8")])
    assert played.moves == ("Nf3", "Nf6", "Ng1", "Ng8")
    assert played.keys[-1] == START


def test_what_is_left_out() -> None:
    assert play([RawGame(("e4",), False), RawGame((), True)]) == []


def test_moves_are_written_in_one_way_and_equal_games_are_one() -> None:
    (played,) = play([game("f3 e5 g4 Qh4"), game("f3 e5 g4 Qh4#")])
    assert played.moves[-1] == "Qh4#"


def test_the_order_of_the_files_does_not_matter() -> None:
    games = [game("e4 e5"), game("d4"), game("e4 c5")]
    assert play(games) == play(reversed(games))
    assert len(play(games)) == 3


def test_the_result_in_a_pgn() -> None:
    one = '[Result "0-1"]\n[Termination "timeout"]\n\n1. e4 0-1\n\n'
    other = '[Termination "X won by resignation"]\n\n1. d4 *\n'
    first, second = read_games(io.StringIO(one + other))
    assert (first.result, first.ending) == ("0-1", Ending.TIMEOUT)
    assert (second.result, second.ending) == ("*", Ending.UNKNOWN)


SHUFFLE = "Nf3 Nf6 Ng1 Ng8 "
STALEMATE = (
    "e3 a5 Qh5 Ra6 Qxa5 h5 h4 Rah6 Qxc7 f6 Qxd7+ Kf7 Qxb7 Qd3 Qxb8 Qh7 Qxc8 Kg6 Qe6"
)


@pytest.mark.parametrize(
    ("moves", "result", "said", "ending"),
    [
        ("f3 e5 g4 Qh4", "0-1", Ending.UNKNOWN, Ending.CHECKMATE),
        ("e4", "1-0", Ending.RESIGNATION, Ending.RESIGNATION),
        ("e4", DRAW, Ending.AGREEMENT, Ending.AGREEMENT),
        ("e4", DRAW, Ending.TIMEOUT, Ending.TIMEOUT),
        (STALEMATE, DRAW, Ending.AGREEMENT, Ending.STALEMATE),
        # The starting position counts as the first time.
        (SHUFFLE * 2, DRAW, Ending.AGREEMENT, Ending.REPETITION),
        (SHUFFLE, DRAW, Ending.AGREEMENT, Ending.AGREEMENT),
        # A game lost on time is not a repetition.
        (SHUFFLE * 2, "1-0", Ending.TIMEOUT, Ending.TIMEOUT),
    ],
)
def test_how_a_game_ended(moves: str, result: str, said: Ending, ending: Ending) -> None:
    (played,) = play([RawGame(tuple(moves.split()), True, result, said)])
    assert (played.result, played.ending) == (result, ending)


def test_fifty_moves() -> None:
    # Counted since the last capture or move of a pawn.
    assert _quiet(["e4", "d5", "exd5", *["Ke2", "Kd7"] * 50]) == 100
    assert _quiet(["Nf3", "Nf6", "O-O", "a8=Q", "Rxa8", "Kf1"]) == 1


def test_an_unreadable_move() -> None:
    with pytest.raises(UnreadableGame):
        play([game("e4 e5 Ke3 Nc6")])
