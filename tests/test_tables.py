from collections.abc import Sequence

import chess

from chess_scriptorium.contents import make_contents
from chess_scriptorium.games import Game, RawGame, play
from chess_scriptorium.keys import START, Key, key_of
from chess_scriptorium.openings import HEADER, index, parse_lines
from chess_scriptorium.tables import DEPTH, Code, belongs, choose, make_tables, place_notes

OPENINGS = index(
    parse_lines(
        "\n".join(
            [
                HEADER,
                "A00\tFirst Opening\t1. a3",
                "A00\tSecond Opening\t1. h3",
                "A00\tThird Opening\t1. d3",
                "A40\tQueen's Pawn\t1. d4",
                "B00\tKing's Pawn\t1. e4",
                "B06\tOther Defense\t1. e4 g6",
                "B06\tOther Defense: Main Line\t1. e4 g6 2. d4 d6",
                "C00\tInvented Defense\t1. e4 e6",
                "C01\tInvented Defense: Quiet Variation\t1. e4 e6 2. d3",
                "C02\tInvented Defense: Sharp Variation, Fast Line\t1. e4 e6 2. d4 d5",
                "C03\tInvented Defense: Quiet Variation, Slow Line\t1. e4 e6 2. d3 d6",
                "D00\tQueen's Pawn: Closed Variation\t1. d4 d5",
            ]
        )
    )
)
SHUFFLE = "Nf3 Nf6 Ng1 Ng8 "


def games(*moves: str) -> list[Game]:
    return play(RawGame(tuple(game.split()), True) for game in moves)


def codes(*moves: str, notes: Sequence[Key] = ()) -> list[Code]:
    return make_tables(games(*moves), notes, OPENINGS)


def after(moves: str) -> Key:
    board = chess.Board()
    for move in moves.split():
        board.push_san(move)
    return key_of(board)


def shown(code: Code) -> list[tuple[int, str, int]]:
    return [(row.number, " ".join(row.moves), row.same) for row in code.rows]


def test_the_rows_in_a_trees_order() -> None:
    (code,) = codes("e4 e6 a3 a6", "e4 e6 h3 a6", "e4 e6 h3 h6", "e4 e6 h3", "e4 e6")
    assert code.name == "C00"
    assert code.above == ("e4", "e6")
    # The move of most games comes first. A game that ends within the moves above, or within
    # another row, has no row.
    assert shown(code) == [
        (1, "e4 e6 h3 a6", 2),
        (2, "e4 e6 h3 h6", 3),
        (3, "e4 e6 a3 a6", 2),
    ]
    assert all(row.games == () for row in code.rows)


def test_games_that_all_end_with_the_moves_above() -> None:
    (code,) = codes("e4 e6 d3", "d3 e6 e4")
    assert code.above == ("e4", "e6", "d3")
    assert code.rows == ()


def test_another_order_of_moves() -> None:
    (code,) = codes("e4 e6 d3 a6", "e4 e6 d3 h6", "d3 e6 e4 a6")
    assert code.above == ("e4", "e6", "d3")
    assert shown(code) == [(1, "e4 e6 d3 a6", 3), (2, "e4 e6 d3 h6", 3)]


def test_an_order_with_more_moves() -> None:
    # The knights go out and back before the position above is reached.
    (code,) = codes("d3 Nf6 Nf3 Ng8 Ng1 e6 e4 a6 " + SHUFFLE * 5 + "a3 h6")
    (row,) = code.rows
    (game,) = row.games
    assert row.moves[:5] == ("e4", "e6", "d3", "a6", "Nf3")
    assert len(row.moves) == DEPTH
    # Four more than in the table.
    assert game.start == DEPTH + 4
    assert game.game.keys[game.start - 1] == row.keys[-1]


def test_a_note_met_only_by_another_order_of_moves() -> None:
    moves = ("e4 e6 d3 a6", "d3 e6 e4 a6")
    assert [code.name for code in codes(*moves)] == ["C01"]
    # The game that met it is also in the table of its code, up to there.
    note = after("d3 e6")
    found = codes(*moves, notes=[note])
    assert [code.name for code in found] == ["A00", "C01"]
    assert found[0].above == ("d3",)
    assert shown(found[0]) == [(1, "d3 e6", 1)]
    place = place_notes([note], found)[note]
    assert (place.code, place.number, place.ply) == ("A00", 1, 2)
    assert (place.row, place.in_footnote) == (1, False)


def test_an_order_that_goes_round_the_position_above() -> None:
    (code,) = codes("e4 g6 a3", "d4 d6 e4 g6")
    assert code.above == ("e4", "g6")
    assert shown(code) == [(1, "e4 g6 a3", 2), (2, "e4 g6 d4 d6", 2)]


def test_a_code_whose_games_share_no_position() -> None:
    (code,) = codes("a3 a6", "h3 h6")
    assert (code.name, code.above) == ("A00", ())
    assert shown(code) == [(1, "a3 a6", 0), (2, "h3 h6", 0)]


def test_games_that_share_a_row() -> None:
    start = "e4 e6 " + SHUFFLE * 6
    (code,) = codes(start + "a3", start + "b3")
    (row,) = code.rows
    assert len(row.moves) == DEPTH
    assert [one.game.moves[-1] for one in row.games] == ["a3", "b3"]

def test_the_games_that_belong_to_the_book() -> None:
    start = "e4 e6 " + SHUFFLE * 6
    (game,) = games(start + "a3 a6 b3")
    assert belongs(game, {after("e4 e6 a3 a6 b3")})
    # The author may write only where it is their turn.
    assert belongs(game, {after("e4 e6 a3 a6")})
    assert not belongs(game, {after("e4 e6 a3"), after("e4 e6")})
    # It ends within the table.
    (short,) = games("e4 e6 a3")
    assert not belongs(short, {after("e4 e6 a3")})


def test_a_game_that_is_too_short_only_in_its_table() -> None:
    # Four of its first moves are not in the table: 25 become 21, and 29 become 25.
    start = "d3 Nf6 Nf3 Ng8 Ng1 e6 e4 a6 "
    short, long = start + SHUFFLE * 4 + "a3", start + SHUFFLE * 5 + "b3"
    notes = frozenset({after(short), after(long)})
    chosen, found = choose(games(short, long), notes, OPENINGS)
    assert chosen == games(long)
    (code,) = found
    (row,) = code.rows
    assert len(row.moves) == DEPTH
    assert [one.game for one in row.games] == chosen


def test_the_code_is_that_of_where_the_row_ends() -> None:
    # The named position comes only after the row.
    (code,) = codes("e4 e6 " + SHUFFLE * 6 + "d4 d5")
    assert code.name == "C00"


def test_the_places_of_the_notes() -> None:
    first, second = codes("e4 e6 d3 a6", "e4 e6 d4 d5")
    notes = [after("e4 e6 d4 d5"), after("e4 e6"), after("e4 e6 d3 a6"), after("h4"), START]
    places = place_notes(notes, [first, second])
    assert {key: (place.code, place.number) for key, place in places.items()} == {
        # The starting position is the first note, though it has no code.
        after("e4 e6"): ("C01", 2),
        after("e4 e6 d3 a6"): ("C01", 3),
        after("e4 e6 d4 d5"): ("C02", 4),
    }
    # It is above the table of C02 too, but its place is the first.
    assert places[after("e4 e6")].row is None
    assert places[after("e4 e6 d3 a6")].row == 1


def test_a_note_beyond_the_table() -> None:
    long = "e4 e6 " + SHUFFLE * 6 + "a3 a6"
    # The last position of the row comes back later too: that is not a second place.
    notes = [after("e4 e6 a3 a6"), after("e4 e6")]
    places = place_notes(notes, codes(long, notes=notes))
    beyond = places[after("e4 e6 a3 a6")]
    assert (beyond.code, beyond.number) == ("C00", 2)
    assert (beyond.row, beyond.in_footnote) == (1, True)
    assert not places[after("e4 e6")].in_footnote


def test_the_contents() -> None:
    found = make_contents(
        codes("a3", "d4 a6", "d4 d5", "e4 e6 d3 a6", "e4 e6 d3 d6", "e4 e6 d4 d5")
    )
    lines = [
        (volume.letter, opening.name, opening.codes, [(v.name, v.codes) for v in opening.variations])
        for volume in found
        for opening in volume.openings
    ]
    assert lines == [
        ("A", "First Opening", ("A00",), []),
        ("A", "Queen's Pawn", ("A40",), []),
        # No game stays in the opening alone: it has no code of its own.
        (
            "C",
            "Invented Defense",
            (),
            [("Quiet Variation", ("C01", "C03")), ("Sharp Variation", ("C02",))],
        ),
        ("D", "Queen's Pawn", (), [("Closed Variation", ("D00",))]),
    ]


def test_an_opening_with_a_code_of_its_own_and_variations() -> None:
    (volume,) = make_contents(codes("e4 e6 a3", "e4 e6 d3 a6"))
    (opening,) = volume.openings
    assert opening.codes == ("C00",)
    assert [one.codes for one in opening.variations] == [("C01",)]
