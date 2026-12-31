"""The text of a note: plain, but for the lines of moves in square brackets.

"[e4 e5; Nf3 (f4 exf4;) Nc6;]" starts from the note's position. A variation, in round
brackets, replaces the move just before it, as in PGN. The rules are in
docs/note-format.md. Whatever does not follow them is an error: only the rules can tell
what was meant, and a guess would be printed as if the author had written it.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import NamedTuple

import chess

EVALUATIONS = {
    sign: sign.replace("-", "\u2212")
    for sign in ("+\u2212", "±", "⩲", "=", "⩱", "∓", "\u2212+", "∞", "+-", "-+")
}
"""As typed, and as printed: with a true minus, which few keyboards have."""

ANNOTATIONS = ("", "!", "?", "!!", "??", "!?", "?!")

BRACKET = re.compile(r"[\[\]]")
BLANK_LINE = re.compile(r"\n[ \t]*\n")
TOKEN = re.compile(r"[;()]|[^\s;()]+", re.ASCII)

CASTLING = re.compile(r"O-O(-O)?|0-0(-0)?")
PIECE_MOVE = re.compile(r"([NBRQK])([a-h]?)([1-8]?)(x?)([a-h][1-8])")
PAWN_MOVE = re.compile(r"(?:([a-h])([1-8]?)(x?))?([a-h][1-8])(?:=?([NBRQ]))?")
SHORT_CAPTURE = re.compile(r"([a-h])(x?)([a-h])(?:=?([NBRQ]))?")
"""A pawn's, with only its two files."""
NO_PIECE_AFTER_EQUALS = re.compile(r"[a-h].*[18]=")


class WrongMoves(ValueError):
    """A line of moves that does not follow the rules."""

    def __init__(self, start: int, reason: str) -> None:
        super().__init__(reason)
        self.start = start
        """Where the mistake is in the text."""
        self.reason = reason


@dataclass(frozen=True)
class Prose:
    text: str


@dataclass(frozen=True)
class Played:
    san: str
    """In full, with its check or mate, however it was typed."""
    annotation: str
    variations: tuple["MoveLine", ...]
    """What could be played instead."""


@dataclass(frozen=True)
class MoveLine:
    moves: tuple[Played, ...]
    evaluation: str | None


Part = Prose | MoveLine


class _Token(NamedTuple):
    text: str
    start: int


def read_text(text: str, board: chess.Board) -> tuple[Part, ...]:
    """The text cut at the square brackets, each line of moves read from the board."""
    parts: list[Part] = []
    done = 0
    while (opening := BRACKET.search(text, done)) is not None:
        start = opening.start()
        if opening[0] == "]":
            raise WrongMoves(start, "[ missing")
        closing = BRACKET.search(text, start + 1)
        blank = BLANK_LINE.search(text, start)
        if (
            closing is None
            or closing[0] == "["
            or (blank is not None and blank.start() < closing.start())
        ):
            raise WrongMoves(start, "] missing")
        if start > done:
            parts.append(Prose(text[done:start]))
        tokens = [
            _Token(token[0], token.start())
            for token in TOKEN.finditer(text, start + 1, closing.start())
        ]
        if not tokens:
            raise WrongMoves(start, "empty brackets")
        parts.append(_LineReader(tokens).read(0, len(tokens), board, variation=False))
        done = closing.end()
    if done < len(text):
        parts.append(Prose(text[done:]))
    return tuple(parts)


class _LineReader:
    """Reads what is between square brackets: a sequence of moves, and in it, between
    round brackets, the variations, sequences too."""

    def __init__(self, tokens: Sequence[_Token]) -> None:
        self._tokens = tokens
        self._closing: dict[int, int] = {}
        """Where each "(" is closed. One that never is, is not here."""
        opened: list[int] = []
        for i, token in enumerate(tokens):
            if token.text == "(":
                opened.append(i)
            elif token.text == ")" and opened:
                self._closing[opened.pop()] = i

    def read(self, first: int, end: int, start: chess.Board, *, variation: bool) -> MoveLine:
        """The tokens from the first to the end, excluded, played from the start."""
        position = start.copy(stack=False)
        before_last: chess.Board | None = None
        """Where a variation starts."""
        moves: list[Played] = []
        black: _Token | None = None
        """A Black move still without its semicolon."""
        evaluation: _Token | None = None
        i = first
        while i < end:
            token = self._tokens[i]
            if token.text == ";":
                if black is None:
                    raise WrongMoves(token.start, "semicolon only after a Black move")
                black = None
                i += 1
                continue
            if black is not None:
                raise WrongMoves(black.start, f"semicolon missing after {black.text}")
            # One that closes a variation is never met: it is skipped below.
            if token.text == ")":
                raise WrongMoves(token.start, "( missing")
            if token.text == "(" and i not in self._closing:
                raise WrongMoves(token.start, ") missing")
            if evaluation is not None:
                raise WrongMoves(evaluation.start, "the evaluation comes last")
            if token.text == "(":
                if before_last is None:
                    raise WrongMoves(token.start, "no move before (")
                close = self._closing[i]
                if close == i + 1:
                    raise WrongMoves(token.start, "empty variation")
                instead = self.read(i + 1, close, before_last, variation=True)
                last = moves[-1]
                moves[-1] = Played(last.san, last.annotation, (*last.variations, instead))
                i = close + 1
                continue
            if token.text in EVALUATIONS:
                # Alone in a line it judges the note's position; in a variation, nothing.
                if variation and not moves:
                    raise WrongMoves(token.start, f"no move before {token.text}")
                evaluation = token
                i += 1
                continue
            move, annotation = _read_move(token, position)
            moves.append(Played(position.san(move), annotation, ()))
            if position.turn == chess.BLACK:
                black = token
            before_last = position.copy(stack=False)
            position.push(move)
            i += 1
        if black is not None:
            raise WrongMoves(black.start, f"semicolon missing after {black.text}")
        return MoveLine(tuple(moves), EVALUATIONS[evaluation.text] if evaluation else None)


def _read_move(token: _Token, board: chess.Board) -> tuple[chess.Move, str]:
    """The move and its annotation."""

    def wrong(reason: str) -> WrongMoves:
        return WrongMoves(token.start, f"{token.text}: {reason}")

    text = token.text
    # On many keyboards on the semicolon's key, and hard to tell from it.
    if ":" in text:
        raise wrong("write ; instead of :")
    unannotated = text.rstrip("!?")
    annotation = text[len(unannotated) :]
    if annotation not in ANNOTATIONS:
        raise wrong("not a move")
    if NO_PIECE_AFTER_EQUALS.fullmatch(unannotated):
        raise wrong("promotion piece missing")
    for sign in EVALUATIONS:
        if text.endswith(sign) and text[0].isalnum():
            raise wrong(f"put a space before {sign}")
    check = unannotated[-1:] if unannotated.endswith(("+", "#")) else ""
    name = unannotated.removesuffix(check)

    capture = False
    promotion = ""
    if CASTLING.fullmatch(name):
        kingside = len(name) == 3
        found = _legal(
            board,
            lambda move: board.is_castling(move)
            and board.is_kingside_castling(move) == kingside,
        )
    elif piece := PIECE_MOVE.fullmatch(name):
        letter, file, rank, x, to = piece.groups()
        capture = bool(x)
        kind = chess.PIECE_SYMBOLS.index(letter.lower())
        found = _legal(
            board,
            lambda move: board.piece_type_at(move.from_square) == kind
            and move.to_square == chess.parse_square(to)
            and _is_from(move, file, rank)
            # Castling is never written as a king's move.
            and not board.is_castling(move),
        )
    elif pawn := PAWN_MOVE.fullmatch(name):
        file, rank, x, to, promoted = (group or "" for group in pawn.groups())
        capture = bool(x)
        promotion = promoted
        found = _legal(
            board,
            lambda move: board.piece_type_at(move.from_square) == chess.PAWN
            and move.to_square == chess.parse_square(to)
            # "g5" is never a capture: the file it comes from is needed.
            and _is_from(move, file or to[0], rank),
        )
    elif short := SHORT_CAPTURE.fullmatch(name):
        file, x, to, promoted = (group or "" for group in short.groups())
        capture = bool(x)
        promotion = promoted
        found = _legal(
            board,
            lambda move: board.piece_type_at(move.from_square) == chess.PAWN
            and file != to
            and _is_from(move, file, "")
            and chess.square_file(move.to_square) == chess.FILE_NAMES.index(to),
        )
    else:
        raise wrong("not a move")

    if not found:
        raise wrong("illegal move")
    if not promotion and all(move.promotion for move in found):
        raise wrong("promotion piece missing")
    piece_promoted = chess.PIECE_SYMBOLS.index(promotion.lower()) if promotion else None
    moves = [move for move in found if move.promotion == piece_promoted]
    if not moves:
        raise wrong("illegal move")
    if len(moves) > 1:
        names = " or ".join(board.san(move).rstrip("+#") for move in moves)
        raise wrong(f"ambiguous: {names}")
    move = moves[0]
    if capture and not board.is_capture(move):
        raise wrong("not a capture")
    reason = _wrong_check(check, board, move)
    if reason is not None:
        raise wrong(reason)
    return move, annotation


def _legal(board: chess.Board, wanted: Callable[[chess.Move], bool]) -> list[chess.Move]:
    return [move for move in board.legal_moves if wanted(move)]


def _is_from(move: chess.Move, file: str, rank: str) -> bool:
    """Whether it starts on the file and the rank, where given."""
    square = chess.square_name(move.from_square)
    return file in ("", square[0]) and rank in ("", square[1])


def _wrong_check(sign: str, board: chess.Board, move: chess.Move) -> str | None:
    """What is wrong with the sign after the move, if anything."""
    after = board.copy(stack=False)
    after.push(move)
    if after.is_checkmate():
        if sign == "#":
            return None
        return "mate: # instead of +" if sign else "mate: # missing"
    if sign == "#":
        return "not mate"
    if after.is_check():
        return None if sign else "check: + missing"
    return "not check" if sign else None
