"""The PDF, made by Quarto from the files of the book."""

import os
import shutil
import subprocess
from collections.abc import Sequence
from importlib.resources import files
from pathlib import Path

from chess_scriptorium.pages import File, cover_file
from chess_scriptorium.settings import BookSettings, SettingsError

TEMPLATE = ("typst-show.typ", "in-header.typ", "before-body.typ")
NAME = "book.pdf"


class PdfError(Exception):
    """Quarto is missing, or did not make the PDF."""


def read_introduction(settings: BookSettings) -> str | None:
    if settings.introduction is None:
        return None
    if not settings.introduction.is_file():
        raise SettingsError("The introduction named in the settings does not exist")
    return settings.introduction.read_text(encoding="utf-8-sig")


def make_pdf(written: Sequence[File], settings: BookSettings, folder: Path) -> Path:
    """In the folder, which is only for this: what Quarto works on is in "source" there."""
    quarto = shutil.which("quarto")
    if quarto is None:
        raise PdfError("Quarto is missing: install it from https://quarto.org")
    source = folder / "source"
    # What is left of another book would be printed in this one, or stop it.
    if source.exists():
        shutil.rmtree(source)
    _write(written, settings, source)
    done = subprocess.run(
        [quarto, "render", str(source), "--to", "typst"], capture_output=True, check=False
    )
    made = source / "_book" / NAME
    if done.returncode != 0 or not made.is_file():
        said = (done.stdout + done.stderr).decode("utf-8", errors="replace").strip()
        raise PdfError(f"Quarto did not make the PDF:\n{said}")
    os.replace(made, folder / NAME)
    return folder / NAME


def _write(written: Sequence[File], settings: BookSettings, source: Path) -> None:
    for file in written:
        path = source / file.name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(file.text, encoding="utf-8", newline="\n")
    template = files("chess_scriptorium").joinpath("template")
    for name in TEMPLATE:
        text = template.joinpath(name).read_text(encoding="utf-8")
        (source / name).write_text(text, encoding="utf-8", newline="\n")
    if settings.cover is not None:
        if not settings.cover.is_file():
            raise SettingsError("The cover named in the settings does not exist")
        shutil.copyfile(settings.cover, source / cover_file(settings))
