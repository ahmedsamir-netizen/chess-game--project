"""Draws the chessboard: squares, coordinates, highlights, pieces and the
promotion picker. It only draws - clicks are interpreted by ChessGUI."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import chess
import pygame

from game.board import ChessBoard
from gui.layout import Layout
from gui.piece_renderer import PieceRenderer
from utils.constants import (CHECK_HIGHLIGHT, DARK_SQUARE, LAST_MOVE_HIGHLIGHT,
                             LEGAL_MOVE_MARKER, LIGHT_SQUARE, PANEL_BG, PANEL_TEXT,
                             PICKER_HOVER, SELECTED_HIGHLIGHT)

PROMOTION_PIECES = (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT)


@dataclass
class ViewState:
    """Everything the board needs to know about the current interaction."""
    flipped: bool = False
    selected: Optional[chess.Square] = None
    targets: Dict[chess.Square, bool] = field(default_factory=dict)  # square -> is capture
    last_move: Optional[chess.Move] = None
    promotion_color: Optional[chess.Color] = None   # set while the picker is open


class BoardView:
    def __init__(self, renderer: PieceRenderer) -> None:
        self.renderer = renderer
        self._font_cache: Dict[int, pygame.font.Font] = {}

    # ------------------------------------------------------------------ board
    def draw(self, surface: pygame.Surface, layout: Layout, board: ChessBoard,
             state: ViewState) -> None:
        size = layout.square_size
        in_check = board.king_square(board.turn) if board.is_check() else None
        last = (state.last_move.from_square, state.last_move.to_square) if state.last_move else ()

        for square in chess.SQUARES:
            rect = layout.square_rect(square, state.flipped)
            pygame.draw.rect(surface, LIGHT_SQUARE if self._is_light(square) else DARK_SQUARE, rect)
            if square in last:
                self._tint(surface, rect, LAST_MOVE_HIGHLIGHT)
            if square == state.selected:
                self._tint(surface, rect, SELECTED_HIGHLIGHT)
            if square == in_check:
                self._tint(surface, rect, CHECK_HIGHLIGHT)

        self._draw_coordinates(surface, layout, state.flipped)

        for square, piece in board.pieces():
            rect = layout.square_rect(square, state.flipped)
            surface.blit(self.renderer.get(piece, size), rect)

        for square, is_capture in state.targets.items():   # on top of the pieces
            self._draw_target_marker(surface, layout.square_rect(square, state.flipped), is_capture)

    @staticmethod
    def _tint(surface: pygame.Surface, rect: pygame.Rect, rgba) -> None:
        overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
        overlay.fill(rgba)
        surface.blit(overlay, rect)

    @staticmethod
    def _draw_target_marker(surface: pygame.Surface, rect: pygame.Rect, is_capture: bool) -> None:
        overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
        centre = (rect.width // 2, rect.height // 2)
        if is_capture:    # ring around an enemy piece
            pygame.draw.circle(overlay, LEGAL_MOVE_MARKER, centre, rect.width // 2 - 2,
                               max(3, rect.width // 10))
        else:             # dot on an empty square
            pygame.draw.circle(overlay, LEGAL_MOVE_MARKER, centre, rect.width // 7)
        surface.blit(overlay, rect)

    def _draw_coordinates(self, surface: pygame.Surface, layout: Layout, flipped: bool) -> None:
        """File letters along the bottom row, rank numbers down the left column."""
        font = self._font(max(12, layout.square_size // 5))
        bottom_rank = 7 if flipped else 0
        left_file = 7 if flipped else 0
        for index in range(8):
            letter_square = chess.square(index, bottom_rank)
            number_square = chess.square(left_file, index)
            letter = font.render(chr(97 + index), True, self._opposite_colour(letter_square))
            number = font.render(str(index + 1), True, self._opposite_colour(number_square))
            rect = layout.square_rect(letter_square, flipped)
            surface.blit(letter, (rect.right - letter.get_width() - 3,
                                  rect.bottom - letter.get_height() - 1))
            rect = layout.square_rect(number_square, flipped)
            surface.blit(number, (rect.left + 3, rect.top + 1))

    @staticmethod
    def _is_light(square: chess.Square) -> bool:
        return (chess.square_file(square) + chess.square_rank(square)) % 2 == 1

    def _opposite_colour(self, square: chess.Square):
        """Label colour: the colour of the *other* kind of square, so it stays readable."""
        return DARK_SQUARE if self._is_light(square) else LIGHT_SQUARE

    def _font(self, size: int) -> pygame.font.Font:
        if size not in self._font_cache:
            self._font_cache[size] = pygame.font.Font(None, size)
        return self._font_cache[size]

    # -------------------------------------------------------- promotion picker
    def promotion_choices(self, layout: Layout) -> List[Tuple[pygame.Rect, chess.PieceType]]:
        """Clickable tiles of the picker, centred on the board."""
        tile = round(layout.square_size * 1.25)
        total = tile * len(PROMOTION_PIECES)
        left = layout.board_rect.centerx - total // 2
        top = layout.board_rect.centery - tile // 2
        return [(pygame.Rect(left + i * tile, top, tile, tile), piece_type)
                for i, piece_type in enumerate(PROMOTION_PIECES)]

    def draw_promotion_picker(self, surface: pygame.Surface, layout: Layout,
                              color: chess.Color, mouse_pos) -> None:
        dim = pygame.Surface(layout.board_rect.size, pygame.SRCALPHA)
        dim.fill((0, 0, 0, 150))
        surface.blit(dim, layout.board_rect)

        choices = self.promotion_choices(layout)
        box = choices[0][0].unionall([rect for rect, _ in choices]).inflate(24, 60)
        pygame.draw.rect(surface, PANEL_BG, box, border_radius=10)
        font = self._font(max(20, layout.square_size // 3))
        title = font.render("Promote pawn to:", True, PANEL_TEXT)
        surface.blit(title, (box.centerx - title.get_width() // 2, box.top + 8))
        for rect, piece_type in choices:
            hovered = rect.collidepoint(mouse_pos)
            tile = rect.inflate(-8, -8)                    # small gap between the tiles
            pygame.draw.rect(surface, PICKER_HOVER if hovered else LIGHT_SQUARE, tile,
                             border_radius=6)
            icon = self.renderer.get(chess.Piece(piece_type, color), tile.width)
            surface.blit(icon, tile)
