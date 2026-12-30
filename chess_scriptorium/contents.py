"""The table of contents: headings, their order, and the notes' titles."""

from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from chess_scriptorium.keys import Key
from chess_scriptorium.openings import Heading, Openings, heading_of
from chess_scriptorium.paths import MainPath

START_TITLE = "The starting position"


@dataclass(frozen=True)
class Entry:
    key: Key
    title: str


@dataclass(frozen=True)
class Division:
    """A chapter, a section or a subsection."""

    title: str
    entries: tuple[Entry, ...]
    """The notes whose name goes no deeper: they come before the divisions."""
    divisions: tuple["Division", ...]


@dataclass(frozen=True)
class Contents:
    start: Entry | None
    """The note on the starting position, before every chapter."""
    chapters: tuple[Division, ...]


@dataclass(frozen=True)
class _Named:
    path: MainPath
    name: str


def build(paths: Sequence[MainPath], openings: Openings) -> Contents:
    """The paths are in the book's order, kept under each heading."""
    start = next((Entry(path.key, START_TITLE) for path in paths if not path.moves), None)
    named = [_Named(path, _name(path, openings)) for path in paths if path.moves]
    titles = _titles(named)
    notes: dict[Heading, list[Entry]] = {}
    for note, title in zip(named, titles, strict=True):
        notes.setdefault(heading_of(note.name), []).append(Entry(note.path.key, title))
    return Contents(start, _divisions((), notes, openings))


def _name(path: MainPath, openings: Openings) -> str:
    """The name of the path's last position that has one. Every first move has."""
    return next(
        openings.names[edge.target]
        for edge in reversed(path.moves)
        if edge.target in openings.names
    )


def _divisions(
    above: Heading, notes: dict[Heading, list[Entry]], openings: Openings
) -> tuple[Division, ...]:
    depth = len(above) + 1
    below = {heading[:depth] for heading in notes if len(heading) >= depth and heading[: depth - 1] == above}
    return tuple(
        Division(
            heading[-1], tuple(notes.get(heading, [])), _divisions(heading, notes, openings)
        )
        for heading in sorted(below, key=lambda heading: openings.ranks[heading])
    )


def _titles(notes: Sequence[_Named]) -> list[str]:
    """Each shows its last move, or as many as it takes to have no equal."""
    shown = [1] * len(notes)
    while True:
        titles = [_title(note, count) for note, count in zip(notes, shown, strict=True)]
        times = Counter(titles)
        if len(times) == len(titles):
            return titles
        # Equal titles end with the same moves at the same numbers, and different
        # paths differ somewhere before: there is always another move to show.
        shown = [
            count + 1 if times[title] > 1 else count
            for title, count in zip(titles, shown, strict=True)
        ]


def _title(note: _Named, count: int) -> str:
    return f"{note.name}, after {last_moves(note.path, count)}"


def last_moves(path: MainPath, count: int) -> str:
    """"3. Bc4", "3...exd5", "4. c3 d6", "3...exd5 4. Bd3"."""
    first = max(len(path.moves) - count, 0)
    words: list[str] = []
    for ply in range(first, len(path.moves)):
        san = path.moves[ply].san
        number = ply // 2 + 1
        if ply % 2 == 0:
            words.append(f"{number}. {san}")
        elif ply == first:
            words.append(f"{number}...{san}")
        else:
            words.append(san)
    return " ".join(words)


def render(contents: Contents) -> str:
    """As text: headings indented by their depth, notes after a hyphen."""
    lines = [f"- {contents.start.title}"] if contents.start else []
    for chapter in contents.chapters:
        if lines:
            lines.append("")
        lines.extend(_render(chapter, 0))
    return "".join(f"{line}\n" for line in lines)


def _render(division: Division, depth: int) -> Iterator[str]:
    yield "  " * depth + division.title
    for entry in division.entries:
        yield "  " * (depth + 1) + f"- {entry.title}"
    for inner in division.divisions:
        yield from _render(inner, depth + 1)
