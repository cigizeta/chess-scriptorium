"""The user's settings, from a file that is never committed."""

import tomllib
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

FILE = "settings.toml"
EXAMPLE = "settings.example.toml"

KNOWN = {
    "notes": {"repository"},
    "games": {"lichess", "chesscom", "finished_since"},
    "masters": {"files"},
}


class SettingsError(Exception):
    """The settings are missing or wrong."""


@dataclass(frozen=True)
class Accounts:
    """Whose games count."""

    lichess: tuple[str, ...]
    chesscom: tuple[str, ...]


@dataclass(frozen=True)
class Settings:
    notes: Path
    """The clone of the notes' repository."""
    accounts: Accounts
    finished_since: date | None
    """Games finished before this day do not count. None: they all do."""
    masters: tuple[Path, ...]


def read_settings(folder: Path) -> Settings:
    path = folder / FILE
    if not path.is_file():
        raise SettingsError(f"There is no {FILE}: copy {EXAMPLE} and write your own values")
    return parse_settings(path.read_text(encoding="utf-8-sig"), folder)


def parse_settings(text: str, folder: Path) -> Settings:
    """Relative paths start from the folder given."""
    try:
        found = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise SettingsError(f"{FILE}: {error}") from error
    # A misspelled setting would otherwise be ignored without a word.
    for name, table in found.items():
        if name not in KNOWN or not isinstance(table, dict):
            raise SettingsError(f"{FILE}: unknown: {name}")
        unknown = sorted(set(table) - KNOWN[name])
        if unknown:
            raise SettingsError(f"{FILE}: unknown in [{name}]: {', '.join(unknown)}")
    notes, games, masters = (found.get(name, {}) for name in KNOWN)

    repository = notes.get("repository")
    if not isinstance(repository, str) or not repository:
        raise SettingsError(f"{FILE} does not say where the notes are")
    accounts = Accounts(
        _accounts(games.get("lichess", [])), _accounts(games.get("chesscom", []))
    )
    if not accounts.lichess and not accounts.chesscom:
        raise SettingsError(f"{FILE} names no account")
    return Settings(
        folder / repository,
        accounts,
        _day(games.get("finished_since")),
        tuple(folder / name for name in _strings(masters.get("files", []))),
    )


def _strings(value: object) -> list[str]:
    if not isinstance(value, list):
        raise SettingsError(f'{FILE}: accounts and files are written as lists, like ["one"]')
    strings = [item for item in value if isinstance(item, str) and item]
    if len(strings) != len(value):
        raise SettingsError(f'{FILE}: a list has something that is not a text, like "one"')
    return strings


def _accounts(value: object) -> tuple[str, ...]:
    names = [name.lower() for name in _strings(value)]
    # They become part of addresses and of folders' names.
    if not all(name.replace("-", "").replace("_", "").isalnum() for name in names):
        raise SettingsError(f"{FILE}: an account's name is not valid")
    return tuple(dict.fromkeys(names))


def _day(value: object) -> date | None:
    if value is None:
        return None
    # A moment is a date too, for Python.
    if not isinstance(value, date) or isinstance(value, datetime):
        raise SettingsError(f"{FILE}: finished_since is a day without quotes, like 2020-01-31")
    return value
