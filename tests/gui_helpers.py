"""Helpers that drive the real window with synthetic mouse clicks (shared by the GUI
and integration tests). Importing this module requires pygame."""

import time

import chess
import pygame

from game.game_manager import GameManager
from gui.chess_gui import ChessGUI


def make_gui(**game_kwargs) -> ChessGUI:
    window = ChessGUI(GameManager(**game_kwargs))
    window.draw()                    # a first draw positions the panel buttons
    return window


def click(window: ChessGUI, pos) -> None:
    window.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))


def click_square(window: ChessGUI, square: chess.Square) -> None:
    click(window, window.layout.square_rect(square, window.view.flipped).center)


def click_button(window: ChessGUI, action: str) -> None:
    window.draw()
    click(window, window.panel.buttons[action].center)


def wait_for_ai(window: ChessGUI, timeout: float = 30) -> None:
    """Run the update loop until the AI has replied (or the game is over)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        window.update()
        if not window.game.is_ai_turn and not window.worker.busy:
            return
        time.sleep(0.005)
    raise AssertionError("AI never answered")


def click_move(window: ChessGUI, move: chess.Move, promotion=chess.QUEEN) -> None:
    """Play `move` the way a person would: click the piece, click the target
    (and pick a piece in the promotion dialog if one opens)."""
    click_square(window, move.from_square)
    click_square(window, move.to_square)
    if window.pending_promotion is not None:
        for rect, piece_type in window.board_view.promotion_choices(window.layout):
            if piece_type == (move.promotion or promotion):
                click(window, rect.center)
