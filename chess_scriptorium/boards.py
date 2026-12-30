"""The drawing of a position.

The squares and the pieces are files shared by all the pages: a page only says where the
pieces are. Whole drawings would make a page many times larger.
"""

import chess
import chess.svg

from chess_scriptorium.settings import Palette

BOARD = "board.svg"
SIZE = 394
"""Of python-chess's drawing: eight squares of 45, the coordinates and the borders."""
SQUARE = 45
OFFSET = 17
"""Of the first square, from the drawing's edge."""
SIDE = 20
"""Added at the left and at the right, so that the board stays in the middle."""
MARK = 12


def piece_file(piece: chess.Piece) -> str:
    # Not "N" and "n": Windows takes them for one name.
    return f"pieces/{'w' if piece.color == chess.WHITE else 'b'}{piece.symbol().lower()}.svg"


def shared_files(palette: Palette) -> dict[str, str]:
    """The empty board and the pieces, by their names."""
    empty = chess.svg.board(
        chess.Board(None),
        borders=True,
        colors={
            "square light": mix(palette.paper, palette.text, 0.06),
            "square dark": mix(palette.paper, palette.text, 0.36),
            "margin": palette.paper,
            "coord": palette.text,
            "inner border": palette.text,
            "outer border": palette.paper,
        },
    )
    if f'viewBox="0 0 {SIZE} {SIZE}"' not in empty:
        raise ValueError("python-chess draws the board in another way: its version changed")
    pieces = [
        chess.Piece(kind, color) for color in chess.COLORS for kind in chess.PIECE_TYPES
    ]
    return {BOARD: str(empty)} | {
        piece_file(piece): str(chess.svg.piece(piece)) for piece in pieces
    }


def draw(board: chess.Board, up: str) -> str:
    """As SVG inside a page, White at the bottom. A small square at the right says who is to
    move: at that side's edge, and of its color. The second argument leads from the page's
    folder to the site's."""
    lines = [
        f'<svg class="board" viewBox="{-SIDE} 0 {SIZE + 2 * SIDE} {SIZE}" role="img" '
        f'aria-label="{board.epd(en_passant="legal")}">',
        f'<image href="{up}{BOARD}" width="{SIZE}" height="{SIZE}"/>',
    ]
    for square, piece in sorted(board.piece_map().items()):
        x = OFFSET + chess.square_file(square) * SQUARE
        y = _top(chess.square_rank(square))
        lines.append(
            f'<image href="{up}{piece_file(piece)}" x="{x}" y="{y}" '
            f'width="{SQUARE}" height="{SQUARE}"/>'
        )
    white = board.turn == chess.WHITE
    y = _top(0 if white else 7) + (SQUARE - MARK) // 2
    lines.append(
        f'<rect x="{SIZE}" y="{y}" width="{MARK}" height="{MARK}" '
        f'fill="{"#ffffff" if white else "#000000"}" stroke="#000000" stroke-width="1.5"/>'
    )
    return "\n".join([*lines, "</svg>"])


def _top(rank: int) -> int:
    return OFFSET + (7 - rank) * SQUARE


def mix(one: str, other: str, share: float) -> str:
    """The first color with a share of the other."""
    pairs = zip(_channels(one), _channels(other), strict=True)
    return "#" + "".join(f"{round(a + (b - a) * share):02x}" for a, b in pairs)


def _channels(color: str) -> list[int]:
    return [int(color[i : i + 2], 16) for i in (1, 3, 5)]
