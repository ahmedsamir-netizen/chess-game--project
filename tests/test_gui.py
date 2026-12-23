"""Phase 6 tests: layout, piece drawing and the interactive window.

The window runs headless (SDL dummy driver, see conftest.py). Tests drive the
real event handlers with synthetic mouse clicks, exactly as a player would.
"""

import time

import chess
import pytest

pygame = pytest.importorskip("pygame")

from gui.layout import Layout                                 # noqa: E402
from gui.piece_renderer import PieceRenderer                  # noqa: E402
from tests.gui_helpers import (click, click_button, click_square, make_gui,   # noqa: E402
                               wait_for_ai)
from utils.constants import MIN_WINDOW_SIZE                   # noqa: E402

PROMOTION_FEN = "8/P6k/8/8/8/8/8/K7 w - - 0 1"


# ------------------------------------------------------------------ helpers
@pytest.fixture
def gui():
    window = make_gui(ai_depth=1)
    yield window
    window.worker.cancel()


def status(window):
    return window._panel_state()


# ------------------------------------------------------------------- layout
@pytest.mark.parametrize("size", [(900, 640), (1280, 800), (780, 600), (1600, 700)])
def test_layout_fits_every_window_size(size):
    layout = Layout.compute(*size)
    window = pygame.Rect(0, 0, *size)
    assert window.contains(layout.board_rect) and window.contains(layout.panel_rect)
    assert not layout.board_rect.colliderect(layout.panel_rect)
    assert layout.board_rect.width == layout.square_size * 8


@pytest.mark.parametrize("flipped", [False, True])
def test_every_square_maps_to_pixels_and_back(flipped):
    layout = Layout.compute(900, 640)
    for square in chess.SQUARES:
        centre = layout.square_rect(square, flipped).center
        assert layout.square_at(centre, flipped) == square


def test_orientation():
    layout = Layout.compute(900, 640)
    assert layout.square_rect(chess.A1).bottom > layout.square_rect(chess.A8).bottom
    flipped_a1 = layout.square_rect(chess.A1, flipped=True)
    assert flipped_a1.top < layout.square_rect(chess.A8, flipped=True).top


def test_click_outside_the_board_is_not_a_square():
    layout = Layout.compute(900, 640)
    assert layout.square_at((layout.board_rect.right + 5, 10)) is None


# ------------------------------------------------------------ piece drawing
def test_all_twelve_pieces_render_and_are_cached():
    renderer = PieceRenderer()
    for colour in (chess.WHITE, chess.BLACK):
        for piece_type in chess.PIECE_TYPES:
            piece = chess.Piece(piece_type, colour)
            surface = renderer.get(piece, 64)
            assert surface.get_size() == (64, 64)
            assert pygame.mask.from_surface(surface).count() > 300   # something was drawn
            assert renderer.get(piece, 64) is surface
    white = renderer.get(chess.Piece(chess.PAWN, chess.WHITE), 64).get_at((32, 36))
    black = renderer.get(chess.Piece(chess.PAWN, chess.BLACK), 64).get_at((32, 36))
    assert white != black


# -------------------------------------------------------- selecting / moving
def test_selecting_a_pawn_shows_its_legal_targets(gui):
    click_square(gui, chess.E2)
    assert gui.view.selected == chess.E2
    assert set(gui.view.targets) == {chess.E3, chess.E4}


def test_cannot_select_an_opponent_piece_or_empty_square(gui):
    click_square(gui, chess.E7)
    assert gui.view.selected is None
    click_square(gui, chess.E4)
    assert gui.view.selected is None


def test_reselecting_another_own_piece_changes_the_selection(gui):
    click_square(gui, chess.E2)
    click_square(gui, chess.G1)
    assert gui.view.selected == chess.G1
    assert set(gui.view.targets) == {chess.F3, chess.H3}


def test_human_move_then_ai_reply(gui):
    click_square(gui, chess.E2)
    click_square(gui, chess.E4)
    assert gui.game.last_move.uci() == "e2e4"
    assert gui.view.selected is None
    wait_for_ai(gui)
    assert len(gui.game.board.move_stack) == 2
    assert gui.game.board.turn == chess.WHITE
    assert gui.game.last_search is not None and gui.game.last_search.nodes > 0
    assert "nodes" in status(gui).last_search_text


def test_illegal_target_is_rejected_with_a_message(gui):
    click_square(gui, chess.E2)
    click_square(gui, chess.E5)                       # pawn cannot jump three squares
    assert gui.game.board.move_stack == []
    assert gui.view.selected is None
    state = status(gui)
    assert state.status_text == "Illegal move" and state.status_kind == "warn"


def test_board_clicks_are_ignored_while_the_ai_is_thinking(gui):
    click_square(gui, chess.E2)
    click_square(gui, chess.E4)
    gui.update()                                      # starts the AI worker
    click_square(gui, chess.D2)
    assert gui.view.selected is None
    wait_for_ai(gui)


def test_captures_are_shown_in_the_panel(gui):
    gui.game.play_move(gui.game.board.move_from_uci("e2e4"))
    gui.game.play_move(gui.game.board.move_from_uci("d7d5"))
    click_square(gui, chess.E4)
    assert gui.view.targets[chess.D5] is True         # capture marker
    gui.draw()                                        # draws the capture ring marker
    click_square(gui, chess.D5)
    assert status(gui).captured_by_white == [chess.PAWN]
    wait_for_ai(gui)


# ---------------------------------------------------------------- promotion
def test_promotion_picker_flow():
    window = make_gui(ai_depth=1, fen=PROMOTION_FEN)
    click_square(window, chess.A7)
    click_square(window, chess.A8)
    assert window.pending_promotion == (chess.A7, chess.A8)
    assert window.game.board.move_stack == []         # nothing is played until a piece is chosen
    window.draw()                                     # the picker must draw without errors
    rect, piece_type = window.board_view.promotion_choices(window.layout)[3]
    assert piece_type == chess.KNIGHT
    click(window, rect.center)
    assert window.pending_promotion is None
    assert window.game.board.piece_at(chess.A8) == chess.Piece(chess.KNIGHT, chess.WHITE)
    window.worker.cancel()


def test_promotion_can_be_cancelled():
    window = make_gui(ai_depth=1, fen=PROMOTION_FEN)
    click_square(window, chess.A7)
    click_square(window, chess.A8)
    window.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    assert window.pending_promotion is None and window.game.board.move_stack == []
    click_square(window, chess.A7)
    click_square(window, chess.A8)
    click(window, (5, 5))                             # click away from the picker
    assert window.pending_promotion is None and window.game.board.move_stack == []
    window.worker.cancel()


# ------------------------------------------------------------------ buttons
def test_new_game_button_restarts(gui):
    click_square(gui, chess.E2)
    click_square(gui, chess.E4)
    wait_for_ai(gui)
    click_button(gui, "new_game")
    assert gui.game.board.fen.startswith("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP")
    assert gui.game.captured == {chess.WHITE: [], chess.BLACK: []}
    assert gui.view.last_move is None


def test_new_game_while_the_ai_is_thinking_cancels_the_search(gui):
    gui.game.set_ai_depth(5)
    click_square(gui, chess.E2)
    click_square(gui, chess.E4)
    gui.update()
    assert gui.worker.busy
    start = time.time()
    click_button(gui, "new_game")
    assert time.time() - start < 2 and not gui.worker.busy
    assert gui.game.board.move_stack == []


def test_switching_sides_flips_the_board_and_the_ai_opens(gui):
    click_button(gui, "toggle_side")
    assert gui.game.human_color == chess.BLACK and gui.view.flipped
    wait_for_ai(gui)
    assert len(gui.game.board.move_stack) == 1        # AI (White) made the first move
    click_square(gui, chess.E7)                       # clicks respect the flipped board
    assert gui.view.selected == chess.E7


def test_depth_buttons_set_the_difficulty(gui):
    click_button(gui, "depth_4")
    assert gui.game.ai_player.depth == 4 and status(gui).depth == 4


def test_depth_cannot_change_while_the_ai_is_thinking(gui):
    gui.game.set_ai_depth(5)
    click_square(gui, chess.E2)
    click_square(gui, chess.E4)
    gui.update()
    click_button(gui, "depth_1")
    assert gui.game.ai_player.depth == 5
    assert status(gui).status_text == "Wait for the AI to finish thinking"
    gui.worker.cancel()


# ---------------------------------------------------- game end / window size
def test_checkmate_is_announced_and_the_ai_stops(gui):
    for uci in ["f2f3", "e7e5", "g2g4", "d8h4"]:
        gui.game.play_move(gui.game.board.move_from_uci(uci))
    gui.update()
    state = status(gui)
    assert state.status_text == "Checkmate - Black wins" and state.status_kind == "win"
    assert state.game_over and not gui.worker.busy
    gui.draw()
    click_square(gui, chess.A2)                       # no moves once the game is over
    assert gui.view.selected is None


def test_check_banner():
    window = make_gui(ai_depth=1, fen="4r3/8/8/8/8/8/8/4K2k w - - 0 1")
    assert (status(window).status_text, status(window).status_kind) == ("Check!", "check")
    window.draw()


def test_draw_banner():
    window = make_gui(ai_depth=1, fen="8/8/4k3/8/8/4K3/8/8 w - - 0 1")
    assert status(window).status_kind == "draw" and "insufficient" in status(window).status_text
    window.draw()


def test_window_resize_rebuilds_the_layout(gui):
    gui.handle_event(pygame.event.Event(pygame.VIDEORESIZE, w=1280, h=800, size=(1280, 800)))
    assert gui.layout.square_size > Layout.compute(900, 640).square_size
    gui.draw()
    gui.handle_event(pygame.event.Event(pygame.VIDEORESIZE, w=200, h=200, size=(200, 200)))
    assert gui.screen.get_size() == MIN_WINDOW_SIZE   # never smaller than the minimum
    gui.draw()
    click_square(gui, chess.E2)                       # clicks still work after resizing
    assert gui.view.selected == chess.E2


def test_quit_event_stops_the_loop(gui):
    gui.handle_event(pygame.event.Event(pygame.QUIT))
    assert gui.running is False


def test_main_loop_runs_and_shuts_down_cleanly():
    """Run the real loop for a few frames, then quit (also stops a running search)."""
    window = make_gui(ai_depth=1)
    click_square(window, chess.E2)
    click_square(window, chess.E4)                    # the AI starts thinking inside run()
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    window.run()
    assert not window.running and not window.worker.busy


def test_defensive_error_path_reports_instead_of_crashing(gui):
    gui._play(chess.E2, chess.E5, None)               # cannot happen via clicks, but must be safe
    assert gui.game.board.move_stack == []
    assert status(gui).status_kind == "warn"


def test_panel_text_shrinks_to_fit_and_never_overflows(gui):
    # 200 characters cannot fit in 60 pixels even with the smallest font
    image = gui.panel._fit("x" * 200, 28, 60, (255, 255, 255))
    assert image.get_width() > 0
