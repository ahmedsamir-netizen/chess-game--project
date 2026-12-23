"""The interactive window: turns mouse clicks into moves and keeps the
GameManager, the AI worker and the drawing code working together.

Event loop:  handle_event()  ->  update()  ->  draw()   (60 times per second)
"""

import time
from typing import Optional

import chess
import pygame

from game.board import IllegalMoveError
from game.game_manager import GameManager
from gui.ai_worker import AIWorker
from gui.board_view import BoardView, ViewState
from gui.layout import Layout
from gui.panels import (ACTION_DEPTH_PREFIX, ACTION_NEW_GAME, ACTION_TOGGLE_SIDE,
                        PanelState, SidePanel)
from gui.piece_renderer import PieceRenderer
from utils.constants import FPS, MIN_WINDOW_SIZE, PANEL_BG, WINDOW_SIZE

MESSAGE_SECONDS = 1.8


class ChessGUI:
    def __init__(self, game: Optional[GameManager] = None, size=WINDOW_SIZE) -> None:
        pygame.display.init()      # no sound needed: initialise only what we use
        pygame.font.init()
        pygame.display.set_caption("Chess vs Minimax AI")
        self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.clock = pygame.time.Clock()

        self.game = game or GameManager()
        self.worker = AIWorker()
        renderer = PieceRenderer()
        self.board_view = BoardView(renderer)
        self.panel = SidePanel(renderer)
        self.layout = Layout.compute(*self.screen.get_size())

        self.view = ViewState(flipped=self.game.human_color == chess.BLACK)
        self.pending_promotion: Optional[tuple] = None   # (from_square, to_square)
        self._message = ""
        self._message_until = 0.0
        self.running = True

    # ------------------------------------------------------------- main loop
    def run(self) -> None:
        while self.running:
            for event in pygame.event.get():
                self.handle_event(event)
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)
        self.worker.cancel()
        pygame.quit()

    # ------------------------------------------------------------- input
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            self._resize(event.w, event.h)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.pending_promotion = None
            self._clear_selection()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._on_click(event.pos)

    def _resize(self, width: int, height: int) -> None:
        """Rebuild the layout for the new window size (never below the minimum)."""
        size = (max(width, MIN_WINDOW_SIZE[0]), max(height, MIN_WINDOW_SIZE[1]))
        self.screen = pygame.display.get_surface()   # pygame 2 already resized it
        if self.screen.get_size() != size:           # only too-small windows need fixing
            self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.layout = Layout.compute(*self.screen.get_size())

    def _on_click(self, pos) -> None:
        if self.pending_promotion is not None:
            self._on_promotion_click(pos)
            return
        action = self.panel.action_at(pos)
        if action:
            self._on_action(action)
            return
        square = self.layout.square_at(pos, self.view.flipped)
        if square is not None:
            self._on_square_click(square)

    def _on_action(self, action: str) -> None:
        if action == ACTION_NEW_GAME:
            self._new_game(self.game.human_color)
        elif action == ACTION_TOGGLE_SIDE:
            self._new_game(not self.game.human_color)
        elif action.startswith(ACTION_DEPTH_PREFIX):
            if self.worker.busy:
                self._flash("Wait for the AI to finish thinking")
            else:
                self.game.set_ai_depth(int(action[len(ACTION_DEPTH_PREFIX):]))

    def _new_game(self, human_color: chess.Color) -> None:
        self.worker.cancel()                   # drop any search in progress
        self.game.new_game(human_color)
        self.view = ViewState(flipped=human_color == chess.BLACK)
        self.pending_promotion = None
        self._message = ""

    def _on_square_click(self, square: chess.Square) -> None:
        if not self.game.is_human_turn or self.worker.busy:
            return
        board = self.game.board
        piece = board.piece_at(square)
        if self.view.selected is not None and square in self.view.targets:
            self._try_move(self.view.selected, square)
        elif piece is not None and piece.color == board.turn:
            self._select(square)
        else:
            if self.view.selected is not None and square != self.view.selected:
                self._flash("Illegal move")    # input validation feedback
            self._clear_selection()

    def _select(self, square: chess.Square) -> None:
        board = self.game.board
        self.view.selected = square
        self.view.targets = {m.to_square: board.is_capture(m)
                             for m in board.legal_moves_from(square)}

    def _clear_selection(self) -> None:
        self.view.selected = None
        self.view.targets = {}

    def _try_move(self, from_square: chess.Square, to_square: chess.Square) -> None:
        if self.game.board.is_promotion(from_square, to_square):
            self.pending_promotion = (from_square, to_square)   # ask which piece first
            self.view.promotion_color = self.game.board.turn
        else:
            self._play(from_square, to_square, None)

    def _on_promotion_click(self, pos) -> None:
        for rect, piece_type in self.board_view.promotion_choices(self.layout):
            if rect.collidepoint(pos):
                from_square, to_square = self.pending_promotion
                self.pending_promotion = None
                self.view.promotion_color = None
                self._play(from_square, to_square, piece_type)
                return
        # a click anywhere else cancels the promotion
        self.pending_promotion = None
        self.view.promotion_color = None
        self._clear_selection()

    def _play(self, from_square, to_square, promotion) -> None:
        try:
            move = self.game.board.move_from_squares(from_square, to_square, promotion)
            self.game.play_move(move)
        except IllegalMoveError as error:
            self._flash(str(error))
        self.view.last_move = self.game.last_move
        self._clear_selection()

    # ------------------------------------------------------------- update
    def update(self) -> None:
        """Collect a finished AI move, or start the AI if it is its turn."""
        result = self.worker.poll()
        if result is not None:
            self.game.last_search = result
            self.game.play_move(result.move)
            self.view.last_move = self.game.last_move
        if self.game.is_ai_turn and not self.worker.busy:
            self.worker.start(self.game.ai_player, self.game.board)

    # ------------------------------------------------------------- drawing
    def draw(self) -> None:
        self.screen.fill(PANEL_BG)
        mouse = pygame.mouse.get_pos()
        self.board_view.draw(self.screen, self.layout, self.game.board, self.view)
        self.panel.draw(self.screen, self.layout.panel_rect, self._panel_state(), mouse)
        if self.pending_promotion is not None:
            self.board_view.draw_promotion_picker(self.screen, self.layout,
                                                  self.view.promotion_color, mouse)

    def _panel_state(self) -> PanelState:
        game = self.game
        text, kind = game.status_text(), "info"
        if game.is_over:
            kind = "win" if game.board.winner() is not None else "draw"
        elif text:
            kind = "check"
        if self._message and time.monotonic() < self._message_until:
            text, kind = self._message, "warn"
        search = game.last_search
        return PanelState(
            turn_color=game.board.turn, game_over=game.is_over, thinking=self.worker.busy,
            status_text=text, status_kind=kind, human_color=game.human_color,
            ai_name=game.ai_player.search.display_name, depth=game.ai_player.depth,
            last_search_text=(f"Last move: {search.nodes:,} nodes, {search.seconds:.2f}s"
                              if search else ""),
            captured_by_white=game.captured[chess.WHITE],
            captured_by_black=game.captured[chess.BLACK],
            material=game.material_balance())

    def _flash(self, text: str) -> None:
        self._message = text
        self._message_until = time.monotonic() + MESSAGE_SECONDS
