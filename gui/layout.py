"""Pure geometry: where the board and the side panel go for a given window size,
and how mouse positions map to chess squares. No drawing happens here."""

from dataclasses import dataclass
from typing import Optional

import chess
import pygame

from utils.constants import MIN_PANEL_WIDTH, WINDOW_MARGIN


@dataclass(frozen=True)
class Layout:
    board_rect: pygame.Rect
    square_size: int
    panel_rect: pygame.Rect

    @staticmethod
    def compute(width: int, height: int) -> "Layout":
        """The board takes the largest square that still leaves room for the panel."""
        margin = WINDOW_MARGIN
        room = min(height - 2 * margin, width - MIN_PANEL_WIDTH - 3 * margin)
        square = max(24, room // 8)
        board_size = square * 8
        board = pygame.Rect(margin, (height - board_size) // 2, board_size, board_size)
        panel_x = board.right + margin
        panel = pygame.Rect(panel_x, board.top, max(0, width - panel_x - margin), board_size)
        return Layout(board, square, panel)

    # ------------------------------------------------------ square <-> pixels
    def square_rect(self, square: chess.Square, flipped: bool = False) -> pygame.Rect:
        file, rank = chess.square_file(square), chess.square_rank(square)
        column = 7 - file if flipped else file
        row = rank if flipped else 7 - rank
        return pygame.Rect(self.board_rect.left + column * self.square_size,
                           self.board_rect.top + row * self.square_size,
                           self.square_size, self.square_size)

    def square_at(self, pos, flipped: bool = False) -> Optional[chess.Square]:
        """The square under pixel `pos`, or None if the click is off the board."""
        if not self.board_rect.collidepoint(pos):
            return None
        column = (pos[0] - self.board_rect.left) // self.square_size
        row = (pos[1] - self.board_rect.top) // self.square_size
        file = 7 - column if flipped else column
        rank = row if flipped else 7 - row
        return chess.square(file, rank)
