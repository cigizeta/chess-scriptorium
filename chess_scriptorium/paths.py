"""The main path to each position."""

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass

from chess_scriptorium.counts import Counts, Edge
from chess_scriptorium.keys import START, Key


@dataclass(frozen=True)
class MainPath:
    key: Key
    moves: tuple[Edge, ...]
    """From the starting position."""


@dataclass(frozen=True)
class _Way:
    """A move into a position, and how many games came by it."""

    edge: Edge
    games: int


def positions(counts: Counts) -> frozenset[Key]:
    return frozenset({START, *(edge.target for edge in counts)})


def main_paths(wanted: Iterable[Key], masters: Counts, own: Counts) -> list[MainPath]:
    """The paths to the positions wanted, all of them among the user's.

    They come in the book's order: along the tree they form, a line to its end and
    then the alternatives.
    """
    finder = _Finder(masters, own)
    paths = [MainPath(key, finder.path(key)) for key in set(wanted)]

    def rank(edge: Edge) -> tuple[int, int, str]:
        return -masters.get(edge, 0), -own.get(edge, 0), edge.san

    # A path sorts just before those that continue it, and among the moves from one
    # position the most played comes first: this is the tree's order.
    return sorted(paths, key=lambda path: [rank(edge) for edge in path.moves])


class _Finder:
    def __init__(self, masters: Counts, own: Counts) -> None:
        self._ways = _ways(masters, own)
        self._distances = _distances(self._ways)
        self._chosen: dict[Key, Edge] = {}

    def path(self, key: Key) -> tuple[Edge, ...]:
        while True:
            moves: list[Edge] = []
            seen = {key: 0}
            position = key
            while position != START:
                edge = self._way_into(position)
                moves.append(edge)
                position = edge.source
                if position in seen:
                    self._repair([move.target for move in moves[seen[position] :]])
                    break
                seen[position] = len(moves)
            else:
                return tuple(reversed(moves))

    def _way_into(self, position: Key) -> Edge:
        if position not in self._chosen:
            self._chosen[position] = self._best(self._ways[position])
        return self._chosen[position]

    def _best(self, ways: Iterable[_Way]) -> Edge:
        """The most played. If equal, from the nearest to the start; then by the
        alphabet, so that the same input always gives the same book."""
        best = min(
            ways,
            key=lambda way: (
                -way.games,
                self._distances[way.edge.source],
                way.edge.san,
                way.edge.source,
            ),
        )
        return best.edge

    def _repair(self, circle: list[Key]) -> None:
        """Opens a circle at its position nearest to the start, by letting it be
        reached only from positions nearer still.

        One so repaired is never again the nearest of a circle, since what comes
        before it is nearer: so there is an end to the repairs.
        """
        nearest = min(circle, key=lambda key: (self._distances[key], key))
        self._chosen[nearest] = self._best(
            way
            for way in self._ways[nearest]
            if self._distances[way.edge.source] < self._distances[nearest]
        )


def _ways(masters: Counts, own: Counts) -> dict[Key, list[_Way]]:
    """The moves into each position: the master games' if they have it, else the
    user's."""
    ways: dict[Key, list[_Way]] = {}
    for edge, games in masters.items():
        ways.setdefault(edge.target, []).append(_Way(edge, games))
    known = positions(masters)
    for edge, games in own.items():
        if edge.target not in known:
            ways.setdefault(edge.target, []).append(_Way(edge, games))
    return ways


def _distances(ways: dict[Key, list[_Way]]) -> dict[Key, int]:
    """The fewest moves from the start to each position, along the ways."""
    following: dict[Key, list[Key]] = {}
    for target, found in ways.items():
        for way in found:
            following.setdefault(way.edge.source, []).append(target)
    distances = {START: 0}
    queue = deque([START])
    while queue:
        position = queue.popleft()
        for target in following.get(position, []):
            if target not in distances:
                distances[target] = distances[position] + 1
                queue.append(target)
    return distances
