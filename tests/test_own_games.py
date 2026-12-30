"""Invented games, written as the two sites write theirs."""

import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from chess_scriptorium.games import DRAW, Ending
from chess_scriptorium.own_games import UnknownFormat, read_own


def seconds(year: int, month: int, day: int, hour: int = 0) -> int:
    return int(datetime(year, month, day, hour, tzinfo=UTC).timestamp())


def lichess(folder: Path) -> Path:
    def game(moves: str, ended: int, variant: str = "standard", status: str = "mate") -> str:
        return json.dumps(
            {
                "variant": variant,
                "status": status,
                "createdAt": seconds(2019, 1, 1) * 1000,
                "lastMoveAt": ended * 1000,
                "moves": moves,
            }
        )

    path = folder / "games.ndjson"
    rows = [
        game("e4 e5", seconds(2019, 12, 31, 23)),
        game("d4 d5", seconds(2020, 1, 1)),
        game("c4", seconds(2020, 1, 2), variant="atomic"),
        game("Nf3", seconds(2020, 1, 2), variant="fromPosition"),
        game("b3", seconds(2020, 1, 2), status="started"),
    ]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


def chesscom(folder: Path) -> Path:
    fen = '[FEN "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1"]\n'
    games = [
        {"rules": "chess", "end_time": seconds(2019, 5, 1), "pgn": '[Event "A"]\n\n1. e4 1-0\n'},
        {"rules": "chess", "end_time": seconds(2020, 5, 1), "pgn": '[Event "B"]\n\n1. d4 1-0\n'},
        {"rules": "chess", "end_time": seconds(2020, 5, 1), "pgn": f"{fen}\n1. e3 1-0\n"},
        {"rules": "bughouse", "end_time": seconds(2020, 5, 1)},
    ]
    path = folder / "2020-05.json"
    path.write_text(json.dumps({"games": games}), encoding="utf-8")
    return path


def test_all_the_finished_games(tmp_path: Path) -> None:
    games = read_own([lichess(tmp_path), chesscom(tmp_path)], None)
    assert [game.moves for game in games] == [("e4", "e5"), ("d4", "d5"), ("e4",), ("d4",)]


@pytest.mark.parametrize(
    ("found", "ended"),
    [
        ({"status": "mate", "winner": "white"}, [("1-0", Ending.CHECKMATE)]),
        ({"status": "resign", "winner": "black"}, [("0-1", Ending.RESIGNATION)]),
        ({"status": "outoftime", "winner": "black"}, [("0-1", Ending.TIMEOUT)]),
        # The other side had too few pieces to win.
        ({"status": "outoftime"}, [(DRAW, Ending.TIMEOUT)]),
        ({"status": "stalemate"}, [(DRAW, Ending.STALEMATE)]),
        ({"status": "draw"}, [(DRAW, Ending.AGREEMENT)]),
        ({"status": "unknownFinish"}, [("*", Ending.UNKNOWN)]),
        ({"status": "aborted"}, []),
        ({"status": "noStart", "winner": "white"}, []),
    ],
)
def test_how_lichess_says_the_end(
    tmp_path: Path, found: dict[str, str], ended: list[tuple[str, Ending]]
) -> None:
    path = tmp_path / "games.ndjson"
    whole = {"variant": "standard", "lastMoveAt": seconds(2020, 1, 1) * 1000, "moves": "e4"}
    path.write_text(json.dumps(whole | found), encoding="utf-8")
    assert [(game.result, game.ending) for game in read_own([path], None)] == ended


@pytest.mark.parametrize(
    ("result", "white", "black", "ending"),
    [
        ("0-1", "timeout", "win", Ending.TIMEOUT),
        ("1-0", "win", "resigned", Ending.RESIGNATION),
        (DRAW, "repetition", "repetition", Ending.REPETITION),
        (DRAW, "50move", "50move", Ending.FIFTY_MOVES),
        ("1-0", "win", "a new word", Ending.UNKNOWN),
    ],
)
def test_how_chesscom_says_the_end(
    tmp_path: Path, result: str, white: str, black: str, ending: Ending
) -> None:
    path = tmp_path / "2020-05.json"
    game = {
        "rules": "chess",
        "end_time": seconds(2020, 5, 1),
        "pgn": f'[Result "{result}"]\n\n1. e4 {result}\n',
        "white": {"result": white},
        "black": {"result": black},
    }
    path.write_text(json.dumps({"games": [game]}), encoding="utf-8")
    assert [(one.result, one.ending) for one in read_own([path], None)] == [(result, ending)]


def test_a_game_counts_by_its_end_not_its_beginning(tmp_path: Path) -> None:
    games = read_own([lichess(tmp_path), chesscom(tmp_path)], date(2020, 1, 1))
    assert [game.moves for game in games] == [("d4", "d5"), ("d4",)]


def test_an_empty_answer_has_no_games(tmp_path: Path) -> None:
    path = tmp_path / "recent.ndjson"
    path.write_bytes(b"")
    assert list(read_own([path], None)) == []


@pytest.mark.parametrize("name", ["games.ndjson", "2020-01.json"])
@pytest.mark.parametrize("text", ["not json", "[]", "{}"])
def test_another_format_stops(tmp_path: Path, name: str, text: str) -> None:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    with pytest.raises(UnknownFormat):
        list(read_own([path], None))
