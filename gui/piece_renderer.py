"""Draws chess pieces as vector shapes (no image files, identical on every OS).

Each piece is a list of simple shapes in a 100x100 box. They are drawn 4x larger
on a transparent surface and scaled down once, which gives smooth edges. Results
are cached, so drawing a frame never redraws a shape.
"""

from typing import Dict, Tuple

import chess
import pygame

from utils.constants import (BLACK_PIECE_DETAIL, BLACK_PIECE_FILL, PIECE_OUTLINE,
                             WHITE_PIECE_FILL)

SUPERSAMPLE = 4

_BASE = [("rect", (24, 82, 52, 9)), ("rect", (30, 75, 40, 9))]

# ("poly", points) | ("rect", (x, y, w, h)) | ("circle", (x, y, r)) - filled and outlined
SHAPES = {
    chess.PAWN: _BASE + [
        ("poly", [(42, 40), (58, 40), (62, 54), (68, 76), (32, 76), (38, 54)]),
        ("circle", (50, 30, 12)),
    ],
    chess.ROOK: _BASE + [
        ("poly", [(27, 16), (40, 16), (40, 24), (45, 24), (45, 16), (55, 16), (55, 24),
                  (60, 24), (60, 16), (73, 16), (73, 34), (65, 41), (65, 66), (71, 76),
                  (29, 76), (35, 66), (35, 41), (27, 34)]),
    ],
    chess.KNIGHT: _BASE + [
        ("poly", [(28, 78), (33, 58), (43, 46), (35, 42), (22, 54), (17, 47), (31, 28),
                  (39, 22), (41, 11), (49, 19), (59, 18), (72, 32), (78, 54), (74, 78)]),
        ("circle", (46, 33, 3)),
    ],
    chess.BISHOP: _BASE + [
        ("poly", [(39, 66), (61, 66), (66, 76), (34, 76)]),
        ("rect", (34, 62, 32, 7)),
        ("poly", [(50, 22), (62, 38), (62, 52), (57, 62), (43, 62), (38, 52), (38, 38)]),
        ("circle", (50, 17, 6)),
    ],
    chess.QUEEN: _BASE + [
        ("poly", [(28, 76), (20, 32), (35, 52), (37, 26), (50, 50), (63, 26), (65, 52),
                  (80, 32), (72, 76)]),
        ("circle", (20, 28, 5)), ("circle", (37, 20, 5)), ("circle", (50, 15, 5)),
        ("circle", (63, 20, 5)), ("circle", (80, 28, 5)),
    ],
    chess.KING: _BASE + [
        ("poly", [(34, 76), (28, 50), (34, 36), (66, 36), (72, 50), (66, 76)]),
        ("rect", (46, 8, 8, 28)), ("rect", (38, 15, 24, 8)),
    ],
}

# Extra detail strokes ("line", p1, p2) drawn in the detail colour on top
DETAILS = {
    chess.BISHOP: [("line", (50, 30), (57, 40))],
    chess.KNIGHT: [("line", (43, 52), (52, 44))],
}


class PieceRenderer:
    """Returns (cached) pygame surfaces for pieces of any size."""

    def __init__(self) -> None:
        self._cache: Dict[Tuple[chess.PieceType, chess.Color, int], pygame.Surface] = {}

    def get(self, piece: chess.Piece, size: int) -> pygame.Surface:
        key = (piece.piece_type, piece.color, size)
        if key not in self._cache:
            self._cache[key] = self._render(piece, size)
        return self._cache[key]

    @staticmethod
    def _render(piece: chess.Piece, size: int) -> pygame.Surface:
        big = size * SUPERSAMPLE
        scale = big / 100
        surface = pygame.Surface((big, big), pygame.SRCALPHA)
        fill = WHITE_PIECE_FILL if piece.color == chess.WHITE else BLACK_PIECE_FILL
        detail = PIECE_OUTLINE if piece.color == chess.WHITE else BLACK_PIECE_DETAIL
        stroke = max(2, round(2.4 * scale))

        def point(p):
            return (p[0] * scale, p[1] * scale)

        for kind, data in SHAPES[piece.piece_type]:
            if kind == "poly":
                points = [point(p) for p in data]
                pygame.draw.polygon(surface, fill, points)
                pygame.draw.polygon(surface, PIECE_OUTLINE, points, stroke)
            elif kind == "rect":
                rect = pygame.Rect(*(round(v * scale) for v in data))
                radius = round(2 * scale)
                pygame.draw.rect(surface, fill, rect, border_radius=radius)
                pygame.draw.rect(surface, PIECE_OUTLINE, rect, stroke, border_radius=radius)
            else:  # circle
                x, y, r = data
                centre = (round(x * scale), round(y * scale))
                pygame.draw.circle(surface, fill, centre, round(r * scale))
                pygame.draw.circle(surface, PIECE_OUTLINE, centre, round(r * scale), stroke)
        for _, start, end in DETAILS.get(piece.piece_type, []):
            pygame.draw.line(surface, detail, point(start), point(end), stroke)
        return pygame.transform.smoothscale(surface, (size, size))
