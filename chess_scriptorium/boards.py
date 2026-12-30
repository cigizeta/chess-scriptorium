"""The drawing of a position."""

import chess
import chess.svg

from chess_scriptorium.settings import Palette

SIZE = 394
"""Of python-chess's drawing: eight squares of 45, the coordinates and the borders."""
SQUARE = 45
OFFSET = 17
"""Of the first square, from the drawing's edge."""
SIDE = 20
"""Added at the left and at the right, so that the board stays in the middle."""
MARK = 12


def draw(board: chess.Board, palette: Palette) -> str:
    """As SVG, White at the bottom. A small square at the right says who is to move: at
    that side's edge, and of its color."""
    drawn = chess.svg.board(
        board,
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
    box, end = f'viewBox="0 0 {SIZE} {SIZE}"', "</svg>"
    if box not in drawn or not drawn.endswith(end):
        raise ValueError("python-chess draws the board in another way: its version changed")
    rank = 7 if board.turn == chess.WHITE else 0
    y = OFFSET + rank * SQUARE + (SQUARE - MARK) // 2
    color = "#ffffff" if board.turn == chess.WHITE else "#000000"
    mark = (
        f'<rect x="{SIZE}" y="{y}" width="{MARK}" height="{MARK}" '
        f'fill="{color}" stroke="#000000" stroke-width="1.5"/>'
    )
    wider = f'viewBox="{-SIDE} 0 {SIZE + 2 * SIDE} {SIZE}"'
    return drawn.replace(box, wider, 1).removesuffix(end) + mark + end


def mix(one: str, other: str, share: float) -> str:
    """The first color with a share of the other."""
    pairs = zip(_channels(one), _channels(other), strict=True)
    return "#" + "".join(f"{round(a + (b - a) * share):02x}" for a, b in pairs)


def _channels(color: str) -> list[int]:
    return [int(color[i : i + 2], 16) for i in (1, 3, 5)]
