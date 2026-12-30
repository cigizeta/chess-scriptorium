"""The tables of the openings, one for each code, made from the games."""

from collections import Counter
from collections.abc import Container, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass

import chess

from chess_scriptorium.games import UNKNOWN, Ending, Game
from chess_scriptorium.keys import START, Key, key_of
from chess_scriptorium.openings import Line, Openings

DEPTH = 24
"""The half-moves of a row at most: 12 moves by each side."""


@dataclass(frozen=True)
class Continuation:
    """A game that goes on after its row."""

    game: Game
    start: int
    """How many of its moves come before: the table has them."""


@dataclass(frozen=True)
class Row:
    number: int
    moves: tuple[str, ...]
    """From the first of the game, those above the table too."""
    keys: tuple[Key, ...]
    same: int
    """How many of them are above the table or in the row before."""
    games: tuple[Continuation, ...]
    """Its footnote: they all go on from the last position of the row."""


@dataclass(frozen=True)
class Code:
    name: str
    """As C01."""
    above: tuple[str, ...]
    """The moves above the table. All the games reach the position after them, by whatever
    order. None if they share no such position."""
    keys: tuple[Key, ...]
    """The position after each move above."""
    rows: tuple[Row, ...]
    """None if no game goes on from the moves above."""
    openings: tuple[str, ...]
    """The names, in Lichess's list, of where its games are when their rows end."""


@dataclass(frozen=True)
class _Entry:
    """A game as its table has it."""

    game: Game
    moves: tuple[str, ...]
    keys: tuple[Key, ...]
    longer: int
    """How many more moves the game itself took to get to the same position."""
    replaced: int
    """How many of its first moves the table has in another order."""


type _Games = list[tuple[Game, Line]]


def belongs(game: Game, notes: Container[Key]) -> bool:
    """Whether a game can be in the book: this is not a database of games. It is longer than
    a row, and it was annotated to the end. The last position may have no note, since many
    authors write only on those where it is their turn."""
    return len(game.moves) > DEPTH and any(key in notes for key in game.keys[-2:])


def last_line(game: Game, openings: Openings) -> Line:
    """The last of Lichess's list that the game reaches within its row. Every first move
    has one."""
    return next(
        openings.positions[key]
        for key in reversed(game.keys[:DEPTH])
        if key in openings.positions
    )


def choose(
    games: Sequence[Game], notes: frozenset[Key], openings: Openings
) -> tuple[list[Game], list[Code]]:
    """The games of the book and their tables. Each of them goes on after a full row."""
    chosen = [game for game in games if belongs(game, notes)]
    while True:
        codes = make_tables(chosen, notes, openings)
        going = {one.game for code in codes for row in code.rows for one in row.games}
        kept = [game for game in chosen if game in going]
        if len(kept) == len(chosen):
            return chosen, codes
        # A game that lost moves on its way to a known position can be shorter in its table,
        # and end there: it is too short after all. Without it a table can begin elsewhere.
        chosen = kept


def make_tables(games: Sequence[Game], notes: Iterable[Key], openings: Openings) -> list[Code]:
    """A table has the moves of its code in one order only. A note on a position that some
    game met by another order would then be lost: that game is also, up to there, in the
    table of the position's own code."""
    wanted = frozenset(notes) - {START}
    by_code: dict[str, _Games] = {}
    codes: dict[str, Code] = {}
    entries: dict[str, list[_Entry]] = {}
    new = list(games)
    while new:
        changed: set[str] = set()
        for game in new:
            line = last_line(game, openings)
            by_code.setdefault(line.code, []).append((game, line))
            changed.add(line.code)
        for name in changed:
            above = _moves_above(by_code[name], openings.lines[name])
            entries[name] = [_entry(game, last, above) for game, last in by_code[name]]
            codes[name] = _code(name, above, entries[name], by_code[name])
        # A new row can change the moves above its table, so all is looked at again.
        new = _lost(wanted, [codes[name] for name in sorted(codes)], entries)
    return [codes[name] for name in sorted(codes)]


def _lost(
    wanted: frozenset[Key], codes: Sequence[Code], entries: Mapping[str, Sequence[_Entry]]
) -> list[Game]:
    """The beginnings of games, each up to a position with a note that is in no table."""
    met = {key for code in codes for key in code.keys}
    met.update(key for code in codes for row in code.rows for key in row.keys)
    found: list[Game] = []
    for code in codes:
        for entry in entries[code.name]:
            game = entry.game
            plies = [
                ply
                for ply, key in enumerate(game.keys[: entry.replaced], start=1)
                if key in wanted and key not in met
            ]
            if plies:
                met.update(game.keys[ply - 1] for ply in plies)
                end = plies[-1]
                found.append(Game(game.moves[:end], UNKNOWN, Ending.UNKNOWN, game.keys[:end]))
    return found


def _code(name: str, above: Line | None, entries: Sequence[_Entry], games: _Games) -> Code:
    moves = above.moves if above else ()
    going = [entry for entry in entries if len(entry.moves) > len(moves)]
    names = tuple(sorted({line.name for _, line in games}))
    return Code(name, moves, _positions(moves), _rows(going, len(moves)), names)


def _moves_above(games: _Games, lines: Sequence[Line]) -> Line | None:
    """The list does not say which line defines a code: it is the shortest that all the
    games join."""
    joined = [
        line
        for line in lines
        if len(line.moves) <= DEPTH and all(_joined(game, last, line) for game, last in games)
    ]
    return min(joined, key=lambda line: (len(line.moves), line.moves), default=None)


def _joined(game: Game, last: Line, above: Line) -> Line | None:
    """The line whose moves stand for the first ones of the game. It is the one above the
    table if the game reaches its position; otherwise the last one that the game reaches, if
    that goes on from the one above: an odd order of moves can go round a position."""
    if above.key in game.keys[:DEPTH]:
        return above
    if len(last.moves) <= DEPTH and last.moves[: len(above.moves)] == above.moves:
        return last
    return None


def _entry(game: Game, last: Line, above: Line | None) -> _Entry:
    line = _joined(game, last, above) if above else None
    if line is None:
        return _Entry(game, game.moves, game.keys, 0, 0)
    reached = game.keys.index(line.key) + 1
    if game.moves[:reached] == line.moves:
        return _Entry(game, game.moves, game.keys, 0, 0)
    return _Entry(
        game,
        line.moves + game.moves[reached:],
        _positions(line.moves) + game.keys[reached:],
        reached - len(line.moves),
        reached,
    )


def _positions(moves: Sequence[str]) -> tuple[Key, ...]:
    board = chess.Board()
    keys: list[Key] = []
    for san in moves:
        board.push_san(san)
        keys.append(key_of(board))
    return tuple(keys)


def _rows(entries: Sequence[_Entry], above: int) -> tuple[Row, ...]:
    """In a tree's order: at each branch the move of most games comes first."""
    by_moves: dict[tuple[str, ...], list[_Entry]] = {}
    for entry in entries:
        by_moves.setdefault(entry.moves[:DEPTH], []).append(entry)
    played = Counter(
        entry.moves[:ply]
        for entry in entries
        for ply in range(1, min(len(entry.moves), DEPTH) + 1)
    )

    def place(moves: tuple[str, ...]) -> list[tuple[int, str]]:
        # A line that ends comes just before those that go on.
        return [(-played[moves[: ply + 1]], san) for ply, san in enumerate(moves)]

    ordered = sorted(by_moves, key=place)
    rows: list[Row] = []
    before: tuple[str, ...] = ()
    for i, moves in enumerate(ordered):
        if i + 1 < len(ordered) and ordered[i + 1][: len(moves)] == moves:
            # The next row has all of it.
            continue
        going = sorted(
            (entry.game, len(moves) + entry.longer)
            for entry in by_moves[moves]
            if len(entry.moves) > len(moves)
        )
        games = tuple(Continuation(game, start) for game, start in going)
        keys = by_moves[moves][0].keys[: len(moves)]
        rows.append(Row(len(rows) + 1, moves, keys, max(above, _same(moves, before)), games))
        before = moves
    return tuple(rows)


def _same(one: Sequence[str], other: Sequence[str]) -> int:
    """How many moves they share from the beginning."""
    count = 0
    for a, b in zip(one, other, strict=False):
        if a != b:
            break
        count += 1
    return count


@dataclass(frozen=True)
class NotePlace:
    """Where a note is first met. Its position can be in other tables too: that after 1. e4 is
    in a great many."""

    code: str
    number: int
    """In the whole book."""
    ply: int
    """How many half-moves lead to it."""
    row: int | None
    """None if it is above the table."""
    in_footnote: bool
    """In a game that goes on after the row."""


def place_notes(notes: Iterable[Key], codes: Sequence[Code]) -> Mapping[Key, NotePlace]:
    """The notes met in the games. Each takes its number where it is first met: code by code,
    along the table, row by row, then in the footnotes. The starting position is not here,
    but it is the first: with a note on it, the others begin from 2."""
    noted = frozenset(notes)
    # A game can come back to it, but it belongs to no code.
    wanted = noted - {START}
    count = 1 if START in noted else 0
    places: dict[Key, NotePlace] = {}
    for code in codes:
        for key, ply, row, in_footnote in _met(code):
            if key in wanted and key not in places:
                count += 1
                places[key] = NotePlace(code.name, count, ply, row, in_footnote)
    return places


def _met(code: Code) -> Iterator[tuple[Key, int, int | None, bool]]:
    """All the positions of a code's page, in its order: with the half-moves that lead there,
    the row, and whether it is in the footnote."""
    for ply, key in enumerate(code.keys, start=1):
        yield key, ply, None, False
    for row in code.rows:
        for ply, key in enumerate(row.keys, start=1):
            yield key, ply, row.number, False
    for row in code.rows:
        for one in row.games:
            for ply, key in enumerate(one.game.keys[one.start :], start=len(row.moves) + 1):
                yield key, ply, row.number, True
