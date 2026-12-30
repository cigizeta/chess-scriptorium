"""The site, written to a folder."""

from collections.abc import Mapping
from pathlib import Path

from chess_scriptorium.pages import LIST, Book, cover_file, file_list, make_pages
from chess_scriptorium.settings import BookSettings, SettingsError


class SiteError(Exception):
    """The folder cannot be used."""


def check_empty(folder: Path) -> None:
    """Nothing is ever deleted: a folder with something in it is refused."""
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise SiteError("The folder is not empty: give a new one, or an empty one")


def make_site(book: Book, settings: BookSettings) -> dict[str, bytes]:
    """All its files, by their paths."""
    pages = make_pages(book, settings, _introduction(settings))
    files = {name: text.encode("utf-8") for name, text in pages.items()}
    cover = cover_file(settings)
    if settings.cover is not None and cover is not None:
        if not settings.cover.is_file():
            raise SettingsError("The cover named in the settings does not exist")
        files[cover] = settings.cover.read_bytes()
    return files | {LIST: file_list(list(files)).encode("utf-8")}


def _introduction(settings: BookSettings) -> str | None:
    if settings.introduction is None:
        return None
    if not settings.introduction.is_file():
        raise SettingsError("The introduction named in the settings does not exist")
    return settings.introduction.read_text(encoding="utf-8-sig")


def write_site(files: Mapping[str, bytes], folder: Path) -> None:
    check_empty(folder)
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
