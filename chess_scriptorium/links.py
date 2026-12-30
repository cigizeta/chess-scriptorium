"""The ways from one note to the next, by the moves of the user's games."""

import heapq
from collections import deque
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import NamedTuple

from chess_scriptorium.counts import Counts, Edge
from chess_scriptorium.keys import Key


@dataclass(frozen=True)
class Link:
    source: Key
    target: Key
    moves: tuple[Edge, ...]
    """From one to the other, through positions without a note."""


@dataclass(frozen=True)
class Links:
    """By note, each in the book's order. A note without any is not there."""

    reached_from: Mapping[Key, tuple[Link, ...]]
    leads_to: Mapping[Key, tuple[Link, ...]]


class _Step(NamedTuple):
    edge: Edge
    games: int


_Following = Mapping[Key, Sequence[_Step]]


def find_links(notes: Sequence[Key], games: Counts) -> Links:
    """Each note with the first ones that the moves lead to. The notes are in the
    book's order."""
    stops = frozenset(notes)
    following = _following(stops, games)
    reached_from: dict[Key, list[Link]] = {}
    leads_to: dict[Key, list[Link]] = {}
    for source in notes:
        widths = _widths(source, stops, following)
        for target in notes:
            if target in widths:
                moves = _way(source, target, widths[target], stops, following)
                link = Link(source, target, moves)
                leads_to.setdefault(source, []).append(link)
                reached_from.setdefault(target, []).append(link)
    return Links(
        {key: tuple(found) for key, found in reached_from.items()},
        {key: tuple(found) for key, found in leads_to.items()},
    )


def _following(stops: Collection[Key], games: Counts) -> _Following:
    """The moves from each position, alphabetically, without those after which there
    is no note any more: nearly all, since games go on long after the last."""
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
    following: dict[Key, list[_Step]] = {}
    for edge, played in games.items():
        if edge.target in useful:
            following.setdefault(edge.source, []).append(_Step(edge, played))
    for steps in following.values():
        steps.sort(key=lambda step: step.edge.san)
    return following


def _widths(source: Key, stops: Collection[Key], following: _Following) -> dict[Key, int]:
    """The first notes met from the source, each with the games of the least played move
    on the most played way there: a way is as good as its rarest move."""
    # The most played first, so each position is settled when it is first taken.
    waiting = [(-step.games, step.edge.target) for step in following.get(source, [])]
    heapq.heapify(waiting)
    seen = {source}
    found: dict[Key, int] = {}
    while waiting:
        width, position = heapq.heappop(waiting)
        if position in seen:
            continue
        seen.add(position)
        if position in stops:
            found[position] = -width
            continue
        for step in following.get(position, []):
            if step.edge.target not in seen:
                heapq.heappush(waiting, (max(width, -step.games), step.edge.target))
    return found


def _way(
    source: Key, target: Key, width: int, stops: Collection[Key], following: _Following
) -> tuple[Edge, ...]:
    """The shortest by moves played in at least so many games. Positions are met in the
    alphabetical order of the moves to them, so the first way found is also the first
    alphabetically."""
    came_by: dict[Key, Edge] = {}
    queue = deque([source])
    while target not in came_by:
        position = queue.popleft()
        for step in following.get(position, []):
            reached = step.edge.target
            if step.games < width or reached == source or reached in came_by:
                continue
            if reached in stops and reached != target:
                continue
            came_by[reached] = step.edge
            queue.append(reached)
    moves = [came_by[target]]
    while moves[-1].source != source:
        moves.append(came_by[moves[-1].source])
    return tuple(reversed(moves))
