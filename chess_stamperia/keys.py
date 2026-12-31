"""What tells one position from another."""

import base64
from typing import NewType

import chess

Key = NewType("Key", str)
"""A FEN without its two counters: pieces, side to move, castling, en passant.
En passant is there only when the capture is legal."""

START = Key("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -")

SUFFIX = ".md"


class InvalidNoteName(ValueError):
    """A file's name that is not a position's key."""


def key_of(board: chess.Board) -> Key:
    return Key(board.epd(en_passant="legal"))


def board_of(key: Key) -> chess.Board:
    return chess.Board(f"{key} 0 1")


def encoded(key: Key) -> str:
    """The key in Base32, in lower case and without the final "=": what a position's
    files are named after, whatever their extension.

    In a FEN capitals tell White's pieces from Black's, but Windows does not tell them
    apart in file names. Being an encoding and not a hash, it still gives the position.
    """
    return base64.b32encode(key.encode("ascii")).decode("ascii").rstrip("=").lower()


def note_name(key: Key) -> str:
    return encoded(key) + SUFFIX


def key_from_note_name(name: str) -> Key:
    if not name.endswith(SUFFIX):
        raise InvalidNoteName(f"Not a note's name: {name}")
    digits = name.removesuffix(SUFFIX).upper()
    try:
        # The decoder wants the "=" that the names leave out.
        key = Key(base64.b32decode(digits + "=" * (-len(digits) % 8)).decode("ascii"))
    except ValueError as error:
        raise InvalidNoteName(f"Not a note's name: {name}") from error
    try:
        board = board_of(key)
    except ValueError as error:
        raise InvalidNoteName(f"Not a position: {name}") from error
    # Written any other way, the key would never match the one from the games.
    if not board.is_valid() or key_of(board) != key:
        raise InvalidNoteName(f"Not a position as a note's name writes it: {name}")
    # Another name that decodes to the same key would be a second file for one note.
    if note_name(key) != name:
        raise InvalidNoteName(f"Not a note's name as it is written: {name}")
    return key
