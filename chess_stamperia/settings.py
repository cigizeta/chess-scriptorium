"""The user's settings, from a file that is never committed."""

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

FILE = "settings.toml"
EXAMPLE = "settings.example.toml"

KNOWN = {
    "notes": {"repository"},
    "games": {"lichess", "chesscom", "finished_since"},
    "book": {
        "title", "subtitle", "author", "language", "introduction", "cover", "license", "links",
        "palette",
    },
}
KNOWN_COLORS = {"paper", "text", "accent"}
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
ADDRESS = re.compile(r"https://\S+")
LANGUAGE = re.compile(r"[a-zA-Z]{2,3}(-[a-zA-Z0-9]+)*")


class SettingsError(Exception):
    """The settings are missing or wrong."""


@dataclass(frozen=True)
class Accounts:
    """Whose games count."""

    lichess: tuple[str, ...]
    chesscom: tuple[str, ...]


@dataclass(frozen=True)
class Palette:
    """As "#rrggbb"."""

    paper: str = "#ffffff"
    text: str = "#1a1a1a"
    accent: str = "#2b4a6b"


@dataclass(frozen=True)
class SiteLink:
    """To a place outside the book."""

    name: str
    address: str


@dataclass(frozen=True)
class BookSettings:
    title: str
    author: str
    subtitle: str | None = None
    language: str = "en"
    introduction: Path | None = None
    """In Markdown, unlike the notes."""
    cover: Path | None = None
    """An image, instead of the title page."""
    license: str | None = None
    palette: Palette = Palette()
    links: tuple[SiteLink, ...] = ()
    """At the top of the home page, in this order."""


@dataclass(frozen=True)
class Settings:
    notes: Path
    """The clone of the notes' repository."""
    accounts: Accounts
    finished_since: date | None
    """Games finished before this day do not count. None: they all do."""
    book: BookSettings | None = None


def read_settings(folder: Path) -> Settings:
    path = folder / FILE
    if not path.is_file():
        raise SettingsError(f"There is no {FILE}: copy {EXAMPLE} and write your own values")
    return parse_settings(path.read_text(encoding="utf-8-sig"), folder)


def parse_settings(text: str, folder: Path) -> Settings:
    """Relative paths start from the folder given."""
    found = _tables(text)
    notes, games = (found.get(name, {}) for name in ("notes", "games"))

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
        _book(found["book"], folder) if "book" in found else None,
    )


def parse_book_settings(text: str, folder: Path) -> BookSettings:
    """From a file that needs nothing else, as that of the sample book."""
    return _book(_tables(text).get("book", {}), folder)


def _tables(text: str) -> dict[str, dict[str, object]]:
    try:
        found = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise SettingsError(f"{FILE}: {error}") from error
    # A misspelled setting would otherwise be ignored without a word.
    for name, table in found.items():
        if name == "masters":
            raise SettingsError(f"{FILE}: [masters] is no longer used: remove it")
        if name not in KNOWN or not isinstance(table, dict):
            raise SettingsError(f"{FILE}: unknown: {name}")
        _check_names(name, table, KNOWN[name])
    return found


def _check_names(name: str, table: Mapping[str, object], known: set[str]) -> None:
    unknown = sorted(set(table) - known)
    if unknown:
        raise SettingsError(f"{FILE}: unknown in [{name}]: {', '.join(unknown)}")


def _book(table: Mapping[str, object], folder: Path) -> BookSettings:
    title, author = _text(table, "title"), _text(table, "author")
    if title is None or author is None:
        raise SettingsError(f"{FILE}: [book] needs a title and an author")
    language = _text(table, "language") or "en"
    if not LANGUAGE.fullmatch(language):
        raise SettingsError(f'{FILE}: the language is a code, like "en"')
    introduction, cover = _text(table, "introduction"), _text(table, "cover")
    return BookSettings(
        title,
        author,
        _text(table, "subtitle"),
        language,
        folder / introduction if introduction else None,
        folder / cover if cover else None,
        _text(table, "license"),
        _palette(table.get("palette", {})),
        _links(table.get("links", {})),
    )


def _links(value: object) -> tuple[SiteLink, ...]:
    if not isinstance(value, dict):
        raise SettingsError(f"{FILE}: the links are a table, [book.links]")
    links: list[SiteLink] = []
    for name, address in value.items():
        if not name.strip() or not isinstance(address, str) or not ADDRESS.fullmatch(address):
            raise SettingsError(f'{FILE}: a link is written like Author = "https://..."')
        links.append(SiteLink(name, address))
    return tuple(links)


def _text(table: Mapping[str, object], name: str) -> str | None:
    value = table.get(name)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip() or "\n" in value:
        raise SettingsError(f"{FILE}: {name} is one line of text between quotes")
    return value


def _palette(value: object) -> Palette:
    if not isinstance(value, dict):
        raise SettingsError(f"{FILE}: the palette is a table, [book.palette]")
    _check_names("book.palette", value, KNOWN_COLORS)
    for name, color in value.items():
        if not isinstance(color, str) or not COLOR.fullmatch(color):
            raise SettingsError(f'{FILE}: the color {name} is written like "#1a2b3c"')
    default = Palette()
    return Palette(
        value.get("paper", default.paper),
        value.get("text", default.text),
        value.get("accent", default.accent),
    )


def _strings(value: object) -> list[str]:
    if not isinstance(value, list):
        raise SettingsError(f'{FILE}: accounts are written as lists, like ["one"]')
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
