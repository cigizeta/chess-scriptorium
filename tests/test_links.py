import chess

from chess_scriptorium.counts import Counts, RawGame, count_whole
from chess_scriptorium.keys import START, Key, key_of
from chess_scriptorium.links import Link, find_links


def after(moves: str) -> Key:
    board = chess.Board()
    for move in moves.split():
        board.push_san(move)
    return key_of(board)


def games(*played: str) -> Counts:
    return count_whole(RawGame(tuple(moves.split()), True) for moves in played)


def sans(link: Link) -> str:
    return " ".join(edge.san for edge in link.moves)


def test_only_to_the_first_note_met() -> None:
    knight, bishop = after("e4 e5 Nf3"), after("e4 e5 Nf3 Nc6 Bb5")
    links = find_links([START, knight, bishop], games("e4 e5 Nf3 Nc6 Bb5 a6 Ba4"))
    assert [(link.target, sans(link)) for link in links.leads_to[START]] == [(knight, "e4 e5 Nf3")]
    assert [(link.target, sans(link)) for link in links.leads_to[knight]] == [(bishop, "Nc6 Bb5")]
    assert bishop not in links.leads_to
    assert START not in links.reached_from
    assert [link.source for link in links.reached_from[bishop]] == [knight]


def test_a_note_reached_in_two_ways() -> None:
    queen, english, both = after("d4"), after("c4"), after("d4 Nf6 c4 e6")
    links = find_links([english, queen, both], games("d4 Nf6 c4 e6", "c4 e6 d4 Nf6"))
    assert [(link.source, sans(link)) for link in links.reached_from[both]] == [
        (english, "e6 d4 Nf6"),
        (queen, "Nf6 c4 e6"),
    ]


def test_several_branches_in_the_books_order() -> None:
    king, queen = after("e4"), after("d4")
    played = games("d4", "d4", "e4")
    assert [link.target for link in find_links([START, king, queen], played).leads_to[START]] == [
        king,
        queen,
    ]
    assert [link.target for link in find_links([START, queen, king], played).leads_to[START]] == [
        queen,
        king,
    ]


def test_the_most_played_of_the_ways_between_two_notes() -> None:
    both = after("d4 Nf6 c4 e6")
    rare, common = "c4 e6 d4 Nf6", "d4 Nf6 c4 e6"
    (link,) = find_links([START, both], games(rare, common, common)).leads_to[START]
    assert sans(link) == common
    # Equal: alphabetically.
    (link,) = find_links([START, both], games(common, rare)).leads_to[START]
    assert sans(link) == rare


def test_the_shortest_of_the_ways_as_much_played() -> None:
    pawn = after("e4")
    (link,) = find_links([START, pawn], games("Nf3 Nf6 Ng1 Ng8 e4", "e4")).leads_to[START]
    assert sans(link) == "e4"


def test_round_in_a_circle() -> None:
    knight, end = after("Nf3"), after("Nf3 Nf6 Ng1 Ng8 e4")
    links = find_links([knight, end], games("Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1 Ng8 e4"))
    # Not to itself, though the moves come back to it.
    assert [(link.target, sans(link)) for link in links.leads_to[knight]] == [
        (end, "Nf6 Ng1 Ng8 e4")
    ]


def test_not_through_another_note() -> None:
    first, second, third = after("e4"), after("e4 e5"), after("e4 e5 Nf3")
    links = find_links([first, second, third], games("e4 e5 Nf3"))
    assert [link.target for link in links.leads_to[first]] == [second]
    assert [link.source for link in links.reached_from[third]] == [second]


def test_no_games() -> None:
    links = find_links([START], {})
    assert not links.leads_to
    assert not links.reached_from
