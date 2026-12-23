"""Side panel: turn indicator, status banner, AI info, captured pieces,
difficulty (search depth) selector and the New Game / side buttons."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import chess
import pygame

from gui.piece_renderer import PieceRenderer
from utils.constants import (BUTTON_ACTIVE, BUTTON_BG, BUTTON_DISABLED, BUTTON_HOVER,
                             CAPTURED_STRIP, MAX_SEARCH_DEPTH, MIN_SEARCH_DEPTH, PANEL_BG,
                             PANEL_MUTED, PANEL_TEXT, STATUS_COLORS)

PAD = 14
ACTION_NEW_GAME = "new_game"
ACTION_TOGGLE_SIDE = "toggle_side"
ACTION_DEPTH_PREFIX = "depth_"

DIFFICULTY_NAMES = {1: "Beginner", 2: "Easy", 3: "Medium", 4: "Hard", 5: "Expert"}


@dataclass
class PanelState:
    """A snapshot of the game for drawing (the panel never touches the game itself)."""
    turn_color: chess.Color = chess.WHITE
    game_over: bool = False
    thinking: bool = False
    status_text: str = ""
    status_kind: str = "info"           # key of STATUS_COLORS
    human_color: chess.Color = chess.WHITE
    ai_name: str = "AI"
    depth: int = 3
    last_search_text: str = ""
    captured_by_white: List[chess.PieceType] = field(default_factory=list)
    captured_by_black: List[chess.PieceType] = field(default_factory=list)
    material: int = 0                   # positive = White ahead (in pawns)


class SidePanel:
    def __init__(self, renderer: PieceRenderer) -> None:
        self.renderer = renderer
        self.buttons: Dict[str, pygame.Rect] = {}
        self._fonts: Dict[int, pygame.font.Font] = {}

    def font(self, size: int) -> pygame.font.Font:
        if size not in self._fonts:
            self._fonts[size] = pygame.font.Font(None, size)
        return self._fonts[size]

    # ---------------------------------------------------------------- clicking
    def action_at(self, pos) -> Optional[str]:
        """Id of the button under `pos` (from the last draw), or None."""
        for action, rect in self.buttons.items():
            if rect.collidepoint(pos):
                return action
        return None

    # ----------------------------------------------------------------- drawing
    def draw(self, surface: pygame.Surface, rect: pygame.Rect, state: PanelState,
             mouse_pos) -> None:
        pygame.draw.rect(surface, PANEL_BG, rect, border_radius=12)
        self.buttons = {}
        x, width = rect.left + PAD, rect.width - 2 * PAD
        y = rect.top + PAD

        y = self._text(surface, "Chess vs Minimax AI", x, y, 30, PANEL_TEXT) + 10
        y = self._draw_turn(surface, x, y, width, state) + 8
        y = self._draw_status(surface, x, y, width, state) + 10
        y = self._draw_ai_info(surface, x, y, state) + 10
        you, ai = "You captured", "AI captured"
        white_label, black_label = (you, ai) if state.human_color == chess.WHITE else (ai, you)
        y = self._draw_captured(surface, x, y, width, white_label,
                                state.captured_by_white, chess.BLACK) + 4
        y = self._draw_captured(surface, x, y, width, black_label,
                                state.captured_by_black, chess.WHITE) + 6
        if state.material:
            ahead = "White" if state.material > 0 else "Black"
            note = f"{ahead} is ahead by {abs(state.material)}"
            y = self._text(surface, note, x, y, 22, PANEL_MUTED) + 10
        else:
            y += 6

        y = self._draw_depth_selector(surface, x, y, width, state, mouse_pos) + 12
        side = "White" if state.human_color == chess.WHITE else "Black"
        y = self._button(surface, ACTION_TOGGLE_SIDE, f"You play: {side} (click to switch)",
                         pygame.Rect(x, y, width, 36), mouse_pos) + 8
        self._button(surface, ACTION_NEW_GAME, "New Game", pygame.Rect(x, y, width, 42), mouse_pos,
                     big=True)

    def _text(self, surface, text, x, y, size, colour) -> int:
        image = self.font(size).render(text, True, colour)
        surface.blit(image, (x, y))
        return y + image.get_height()

    def _draw_turn(self, surface, x, y, width, state) -> int:
        if state.game_over:
            label, dot = "Game over", PANEL_MUTED
        elif state.thinking:
            label, dot = "AI is thinking...", (240, 200, 80)
        else:
            who = "White" if state.turn_color == chess.WHITE else "Black"
            you = " (you)" if state.turn_color == state.human_color else " (AI)"
            label, dot = f"{who} to move{you}", \
                (245, 245, 240) if state.turn_color == chess.WHITE else (20, 20, 20)
        pygame.draw.circle(surface, dot, (x + 10, y + 12), 10)
        pygame.draw.circle(surface, PANEL_MUTED, (x + 10, y + 12), 10, 2)
        return self._text(surface, label, x + 28, y + 4, 26, PANEL_TEXT)

    def _draw_status(self, surface, x, y, width, state) -> int:
        box = pygame.Rect(x, y, width, 40)
        pygame.draw.rect(surface, STATUS_COLORS[state.status_kind if state.status_text else "info"],
                         box, border_radius=8)
        text = state.status_text or "Click a piece to move it"
        colour = PANEL_TEXT if state.status_text else PANEL_MUTED
        image = self._fit(text, 26, width - 12, colour)
        surface.blit(image, (box.centerx - image.get_width() // 2,
                             box.centery - image.get_height() // 2))
        return box.bottom

    def _fit(self, text, size, max_width, colour) -> pygame.Surface:
        """Render text, shrinking the font until it fits the available width."""
        while size > 14:
            image = self.font(size).render(text, True, colour)
            if image.get_width() <= max_width:
                return image
            size -= 2
        return self.font(14).render(text, True, colour)

    def _draw_ai_info(self, surface, x, y, state) -> int:
        y = self._text(surface, f"{state.ai_name}, depth {state.depth} "
                       f"({DIFFICULTY_NAMES.get(state.depth, '')})", x, y, 22, PANEL_TEXT)
        return self._text(surface, state.last_search_text or "No AI move yet", x, y + 2, 20,
                          PANEL_MUTED)

    def _draw_captured(self, surface, x, y, width, label, pieces, colour) -> int:
        y = self._text(surface, label + ":", x, y, 20, PANEL_MUTED)
        icon = 28
        # light strip behind the icons so dark pieces stay visible on the dark panel
        pygame.draw.rect(surface, CAPTURED_STRIP, (x, y, width, icon + 4), border_radius=6)
        order = sorted(pieces, key=lambda p: -p)       # most valuable first (queen=5 ... pawn=1)
        for index, piece_type in enumerate(order):
            position = (x + 4 + index * (icon - 8), y + 2)
            if position[0] + icon > x + width:
                break
            surface.blit(self.renderer.get(chess.Piece(piece_type, colour), icon), position)
        return y + icon + 8

    def _draw_depth_selector(self, surface, x, y, width, state, mouse_pos) -> int:
        y = self._text(surface, "Difficulty (search depth):", x, y, 22, PANEL_TEXT) + 4
        count = MAX_SEARCH_DEPTH - MIN_SEARCH_DEPTH + 1
        gap = 6
        size = (width - gap * (count - 1)) // count
        for i, depth in enumerate(range(MIN_SEARCH_DEPTH, MAX_SEARCH_DEPTH + 1)):
            rect = pygame.Rect(x + i * (size + gap), y, size, 38)
            self._button(surface, f"{ACTION_DEPTH_PREFIX}{depth}", str(depth), rect, mouse_pos,
                         active=depth == state.depth, disabled=state.thinking)
        return y + 38

    def _button(self, surface, action, label, rect, mouse_pos, active=False,
                disabled=False, big=False) -> int:
        self.buttons[action] = rect
        if disabled:
            colour = BUTTON_DISABLED
        elif active:
            colour = BUTTON_ACTIVE
        else:
            colour = BUTTON_HOVER if rect.collidepoint(mouse_pos) else BUTTON_BG
        pygame.draw.rect(surface, colour, rect, border_radius=8)
        image = self._fit(label, 28 if big else 24, rect.width - 10,
                          PANEL_MUTED if disabled else PANEL_TEXT)
        surface.blit(image, (rect.centerx - image.get_width() // 2,
                             rect.centery - image.get_height() // 2))
        return rect.bottom
