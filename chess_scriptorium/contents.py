"""The table of contents: the letters, the openings and their variations, each with its codes
as other books have the pages."""

from collections.abc import Sequence
from dataclasses import dataclass

from chess_scriptorium.openings import split_name
from chess_scriptorium.tables import Code


@dataclass(frozen=True)
class Variation:
    name: str
    codes: tuple[str, ...]


@dataclass(frozen=True)
class Opening:
    name: str
    codes: tuple[str, ...]
    """Of its games that are in none of its variations: often there are none, and it is only
    the heading of its variations."""
    variations: tuple[Variation, ...]


@dataclass(frozen=True)
class Volume:
    letter: str
    openings: tuple[Opening, ...]


def make_contents(codes: Sequence[Code]) -> tuple[Volume, ...]:
    """A name has all the codes of its games, so every table is here. One with codes under
    several letters is under each of them."""
    # By letter, opening and variation; None for the opening alone.
    found: dict[str, dict[str, dict[str | None, list[str]]]] = {}
    for code in codes:
        for name in code.openings:
            opening, variation = split_name(name)
            names = found.setdefault(code.name[0], {}).setdefault(opening, {})
            place = names.setdefault(variation, [])
            # Several lines of the list can have the same variation.
            if code.name not in place:
                place.append(code.name)
    return tuple(
        Volume(letter, tuple(_opening(name, openings[name]) for name in _in_order(openings)))
        for letter, openings in found.items()
    )


def _in_order(openings: dict[str, dict[str | None, list[str]]]) -> list[str]:
    """By their first codes, then by name."""
    return sorted(openings, key=lambda name: (min(min(openings[name].values())), name))


def _opening(name: str, found: dict[str | None, list[str]]) -> Opening:
    variations = [
        Variation(variation, tuple(codes))
        for variation, codes in found.items()
        if variation is not None
    ]
    return Opening(
        name,
        tuple(found.get(None, [])),
        tuple(sorted(variations, key=lambda one: (one.codes, one.name))),
    )
