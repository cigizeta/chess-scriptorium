"""Which notes lead to which, by the moves of the user's games."""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from chess_scriptorium.counts import Counts
from chess_scriptorium.keys import Key


@dataclass(frozen=True)
class Links:
    """By note, each in the book's order. A note without any is not there."""

    reached_from: Mapping[Key, tuple[Key, ...]]
    leads_to: Mapping[Key, tuple[Key, ...]]


def find_links(notes: Sequence[Key], games: Counts) -> Links:
    """Each note with the first ones that the moves lead to, through positions without a
    note. The notes are in the book's order."""
    stops = frozenset(notes)
    following = _following(stops, games)
    reached_from: dict[Key, list[Key]] = {}
    leads_to: dict[Key, list[Key]] = {}
    for source in notes:
        met = _first_met(source, stops, following)
        for target in notes:
            if target in met:
                leads_to.setdefault(source, []).append(target)
                reached_from.setdefault(target, []).append(source)
    return Links(
        {key: tuple(found) for key, found in reached_from.items()},
        {key: tuple(found) for key, found in leads_to.items()},
    )


def _following(stops: Collection[Key], games: Counts) -> Mapping[Key, Sequence[Key]]:
    """The positions after each, without those from which no note can be reached any
    more: nearly all, since games go on long after the last."""
    before: dict[Key, list[Key]] = {}
    for edge in games:
        before.setdefault(edge.target, []).append(edge.source)
    useful = set(stops)
    waiting = list(stops)
    while waiting:
        for source in before.get(waiting.pop(), []):
            if source not in useful:
                useful.add(source)
                waiting.append(source)
    following: dict[Key, list[Key]] = {}
    for edge in games:
        if edge.target in useful:
            following.setdefault(edge.source, []).append(edge.target)
    return following


def _first_met(
    source: Key, stops: Collection[Key], following: Mapping[Key, Sequence[Key]]
) -> set[Key]:
    """Never the source itself, though moves can come back to it."""
    seen = {source}
    met: set[Key] = set()
    waiting = [source]
    while waiting:
        for target in following.get(waiting.pop(), []):
            if target in seen:
                continue
            seen.add(target)
            if target in stops:
                met.add(target)
            else:
                waiting.append(target)
    return met
