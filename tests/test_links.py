import chess

from chess_scriptorium.counts import Counts, RawGame, count_whole
from chess_scriptorium.keys import START, Key, key_of
from chess_scriptorium.links import find_links


def after(moves: str) -> Key:
    board = chess.Board()
    for move in moves.split():
        board.push_san(move)
    return key_of(board)


def games(*played: str) -> Counts:
    return count_whole(RawGame(tuple(moves.split()), True) for moves in played)


def test_only_to_the_first_note_met() -> None:
    knight, bishop = after("e4 e5 Nf3"), after("e4 e5 Nf3 Nc6 Bb5")
    links = find_links([START, knight, bishop], games("e4 e5 Nf3 Nc6 Bb5 a6 Ba4"))
    assert links.leads_to == {START: (knight,), knight: (bishop,)}
    assert links.reached_from == {knight: (START,), bishop: (knight,)}


def test_a_note_reached_in_two_ways() -> None:
    queen, english, both = after("d4"), after("c4"), after("d4 Nf6 c4 e6")
    links = find_links([english, queen, both], games("d4 Nf6 c4 e6", "c4 e6 d4 Nf6"))
    assert links.reached_from == {both: (english, queen)}


def test_several_branches_in_the_books_order() -> None:
    king, queen = after("e4"), after("d4")
    played = games("d4", "d4", "e4")
    assert find_links([START, king, queen], played).leads_to == {START: (king, queen)}
    assert find_links([START, queen, king], played).leads_to == {START: (queen, king)}


def test_two_ways_between_the_same_notes_are_one_link() -> None:
    both = after("d4 Nf6 c4 e6")
    links = find_links([START, both], games("c4 e6 d4 Nf6", "d4 Nf6 c4 e6"))
    assert links.leads_to == {START: (both,)}


def test_round_in_a_circle() -> None:
    knight, end = after("Nf3"), after("Nf3 Nf6 Ng1 Ng8 e4")
    links = find_links([knight, end], games("Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1 Ng8 e4"))
    # Not to itself, though the moves come back to it.
    assert links.leads_to == {knight: (end,)}


def test_no_games() -> None:
    links = find_links([START], {})
    assert not links.leads_to
    assert not links.reached_from
