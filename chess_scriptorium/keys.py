"""What tells one position from another."""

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


def key_from_note_name(name: str) -> Key:
    """The key in a note's file name, where "/" is written "-" and a space "_".

    Only the first field has slashes: elsewhere "-" means "none".
    """
    fields = name.removesuffix(SUFFIX).split("_")
    if not name.endswith(SUFFIX) or len(fields) != 4:
        raise InvalidNoteName(f"Not a note's name: {name}")
    key = Key(" ".join([fields[0].replace("-", "/"), *fields[1:]]))
    try:
        board = board_of(key)
    except ValueError as error:
        raise InvalidNoteName(f"Not a position: {name}") from error
    # Written any other way, the key would never match the one from the games.
    if not board.is_valid() or key_of(board) != key:
        raise InvalidNoteName(f"Not a position as a note's name writes it: {name}")
    return key


def note_name(key: Key) -> str:
    return key.replace("/", "-").replace(" ", "_") + SUFFIX
