from datetime import date
from pathlib import Path

import pytest

from chess_scriptorium.settings import (
    EXAMPLE,
    FILE,
    Accounts,
    BookSettings,
    Palette,
    Settings,
    SettingsError,
    parse_book_settings,
    parse_settings,
    read_settings,
)

ROOT = Path(__file__).resolve().parent.parent
HERE = Path("here")

NOTES = '[notes]\nrepository = "../some-notes"\n'
GAMES = '[games]\nlichess = ["one"]\n'


def test_all_the_settings() -> None:
    text = (
        f'{NOTES}[games]\nlichess = ["One", "one"]\nchesscom = ["two_2", "th-ree"]\n'
        'finished_since = 2020-01-31\n[masters]\nfiles = ["data/a.pgn", "b.pgn"]\n'
    )
    assert parse_settings(text, HERE) == Settings(
        HERE / "../some-notes",
        Accounts(("one",), ("two_2", "th-ree")),
        date(2020, 1, 31),
        (HERE / "data/a.pgn", HERE / "b.pgn"),
    )


def test_only_the_necessary_ones() -> None:
    settings = parse_settings(NOTES + GAMES, HERE)
    assert settings.finished_since is None
    assert settings.masters == ()


def test_the_book() -> None:
    text = (
        '[book]\ntitle = "One"\nauthor = "Nobody"\nsubtitle = "Two"\nlanguage = "it"\n'
        'introduction = "a.md"\ncover = "b.png"\nlicense = "None"\n'
        '[book.palette]\npaper = "#F0F0F0"\n'
    )
    book = BookSettings(
        "One", "Nobody", "Two", "it", HERE / "a.md", HERE / "b.png", "None", Palette("#F0F0F0")
    )
    assert parse_settings(NOTES + GAMES + text, HERE).book == book
    assert parse_book_settings(text, HERE) == book
    assert parse_settings(NOTES + GAMES, HERE).book is None


def test_the_example_can_be_read() -> None:
    parse_settings((ROOT / EXAMPLE).read_text(encoding="utf-8"), HERE)


def test_from_the_file(tmp_path: Path) -> None:
    with pytest.raises(SettingsError):
        read_settings(tmp_path)
    (tmp_path / FILE).write_text(NOTES + GAMES, encoding="utf-8")
    assert read_settings(tmp_path).notes == tmp_path / "../some-notes"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "not toml",
        NOTES,
        GAMES,
        f"{NOTES}[games]",
        f'{NOTES}[games]\nlichess = "one"',
        f'{NOTES}[games]\nlichess = ["../one"]',
        f"{NOTES}[games]\nlichess = [1]",
        f"{NOTES}{GAMES}finished_sinc = 2020-01-31",
        f'{NOTES}{GAMES}finished_since = "2020-01-31"',
        f"{NOTES}{GAMES}finished_since = 2020-01-31T10:00:00",
        f"{NOTES}{GAMES}[master]\nfiles = []",
        f'{NOTES}{GAMES}[masters]\nfiles = "a.pgn"',
        f"{NOTES}{GAMES}[book]",
        f'{NOTES}{GAMES}[book]\ntitle = "One"',
        f'{NOTES}{GAMES}[book]\ntitle = "One"\nauthor = 1',
        f'{NOTES}{GAMES}[book]\ntitle = "One"\nauthor = "Nobody"\nlanguage = "a language"',
        f'{NOTES}{GAMES}[book]\ntitle = "One"\nauthor = "Nobody"\npalette = "red"',
        f'{NOTES}{GAMES}[book]\ntitle = "One"\nauthor = "Nobody"\n[book.palette]\npaper = "red"',
        f'{NOTES}{GAMES}[book]\ntitle = "One"\nauthor = "Nobody"\n[book.palette]\nred = "#ff0000"',
    ],
)
def test_wrong_settings(text: str) -> None:
    with pytest.raises(SettingsError):
        parse_settings(text, HERE)
