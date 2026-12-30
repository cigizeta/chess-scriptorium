import io
from compression import zstd
from pathlib import Path

import pytest

from chess_scriptorium.counts import (
    Counts,
    RawGame,
    UnreadableGame,
    count_named,
    count_whole,
    fingerprint,
    load,
    read_files,
    read_games,
    save,
)
from chess_scriptorium.openings import HEADER, Openings, index, parse_lines


def openings(*rows: str) -> Openings:
    return index(parse_lines("\n".join([HEADER, *rows])))


def game(moves: str) -> RawGame:
    return RawGame(tuple(moves.split()), True)


def played(counts: Counts) -> list[tuple[str, int]]:
    return sorted((edge.san, games) for edge, games in counts.items())


PGN = """[Event "One"]
[Variant "Standard"]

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


def test_an_old_encoding_does_not_stop_the_reading(tmp_path: Path) -> None:
    path = tmp_path / "old.pgn"
    path.write_bytes('[White "Jos\u00e9"]\n\n1. e4 *\n'.encode("latin-1"))
    assert [game.moves for game in read_files([path])] == [("e4",)]


def test_a_compressed_file(tmp_path: Path) -> None:
    path = tmp_path / "games.pgn.zst"
    path.write_bytes(zstd.compress(b"1. e4 *\n\n1. d4 *\n"))
    assert [game.moves for game in read_files([path])] == [("e4",), ("d4",)]


def test_a_game_counts_once_for_a_move() -> None:
    counts = count_whole([game("Nf3 Nf6 Ng1 Ng8 Nf3 Nf6"), game("Nf3")])
    assert played(counts) == [("Nf3", 2), ("Nf6", 1), ("Ng1", 1), ("Ng8", 1)]


def test_variants_are_not_counted() -> None:
    variant = RawGame(("e4",), False)
    assert count_whole([variant]) == {}
    assert count_named([variant], openings("B00\tOne\t1. e4")) == {}


def test_moves_are_written_in_one_way() -> None:
    names = openings("A00\tOne\t1. f3 e5 2. g4 Qh4#")
    assert played(count_named([game("f3 e5 g4 Qh4"), game("f3 e5 g4 Qh4#")], names)) == [
        ("Qh4#", 2),
        ("e5", 2),
        ("f3", 2),
        ("g4", 2),
    ]


def test_a_master_game_counts_up_to_its_last_name() -> None:
    names = openings("B00\tOne\t1. e4", "C44\tTwo\t1. e4 e5 2. Nf3 Nc6")
    assert played(count_named([game("e4 e5 Nf3 Nc6 Bc4 Bc5")], names)) == [
        ("Nc6", 1),
        ("Nf3", 1),
        ("e4", 1),
        ("e5", 1),
    ]
    assert played(count_named([game("e4 e5 Nc3")], names)) == [("e4", 1)]
    assert count_named([game("d4 d5")], names) == {}


def test_a_name_reached_by_another_order() -> None:
    names = openings("D06\tOne\t1. d4 d5 2. c4")
    assert played(count_named([game("c4 d5 d4 e6")], names)) == [
        ("c4", 1),
        ("d4", 1),
        ("d5", 1),
    ]


def test_an_unreadable_move() -> None:
    broken = game("e4 e5 Ke3 Nc6")
    names = openings("C20\tOne\t1. e4 e5")
    assert played(count_named([broken], names)) == [("e4", 1), ("e5", 1)]
    with pytest.raises(UnreadableGame):
        count_whole([broken])


def test_saving_and_loading(tmp_path: Path) -> None:
    counts = count_whole([game("e4 e5"), game("d4")])
    path = tmp_path / "data" / "masters.tsv"
    assert load("mark", path) is None
    save(counts, "mark", path)
    assert load("mark", path) == counts
    assert load("another", path) is None


def test_the_fingerprint_follows_the_files_and_the_names(tmp_path: Path) -> None:
    path = tmp_path / "games.pgn"
    path.write_text("1. e4 *\n", encoding="utf-8")
    one = parse_lines(f"{HEADER}\nB00\tOne\t1. e4")
    two = parse_lines(f"{HEADER}\nA40\tTwo\t1. d4")
    before = fingerprint([path], one)
    assert fingerprint([path], one) == before
    assert fingerprint([path], two) != before
    path.write_text("1. e4 e5 *\n", encoding="utf-8")
    assert fingerprint([path], one) != before
