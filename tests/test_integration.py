"""Phase 7 tests: all modules working together, from full games to the command line.

These tests play COMPLETE games (not isolated positions) and check the invariants
that must hold no matter what happens on the board.
"""

import os
import random
import subprocess
import sys

import chess
import pytest

pygame = pytest.importorskip("pygame")

from ai.alpha_beta import AlphaBetaSearch                       # noqa: E402
from ai.minimax import MinimaxSearch                            # noqa: E402
from game.board import ChessBoard, GameStatus                   # noqa: E402
from tests.gui_helpers import (click_button, click_move, make_gui,   # noqa: E402
                               wait_for_ai)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START_PIECES = 32


# ------------------------------------------------------------------- helpers
def alpha_beta_player(depth):
    return lambda board: AlphaBetaSearch(depth).find_best_move(board).move


def random_player(seed):
    rng = random.Random(seed)
    return lambda board: rng.choice(board.legal_moves())


def play_game(white, black, max_plies=400):
    """Play `white` and `black` (functions board -> move) until the game ends."""
    board = ChessBoard()
    while not board.is_game_over() and len(board.move_stack) < max_plies:
        mover = white if board.turn == chess.WHITE else black
        move = mover(board)
        assert board.is_legal(move), f"illegal move {move} in {board.fen}"
        board.make_move(move)
    return board


def assert_consistent(board):
    """Replaying the recorded moves on a fresh board must give the same position."""
    replay = ChessBoard()
    for move in board.move_stack:
        replay.make_move(move)
    assert replay.fen == board.fen


# --------------------------------------------------------- AI vs AI / random
def test_deeper_ai_beats_shallower_ai_by_checkmate():
    board = play_game(alpha_beta_player(2), alpha_beta_player(1))
    assert board.status() is GameStatus.CHECKMATE
    assert board.winner() == chess.WHITE
    assert_consistent(board)


@pytest.mark.parametrize("seed", [1, 2, 3])
@pytest.mark.parametrize("ai_colour", [chess.WHITE, chess.BLACK])
def test_ai_beats_a_random_player(ai_colour, seed):
    ai, rnd = alpha_beta_player(2), random_player(seed)
    board = play_game(ai, rnd) if ai_colour == chess.WHITE else play_game(rnd, ai)
    assert board.status() is GameStatus.CHECKMATE
    assert board.winner() == ai_colour
    assert_consistent(board)


def test_minimax_and_alpha_beta_play_identical_strength_games():
    """Plain Minimax and fully optimized Alpha-Beta must agree on every position's
    score, so a game between them has no 'better' side (checked move by move)."""
    board = ChessBoard()
    for _ in range(12):
        plain = MinimaxSearch(2).find_best_move(board)
        fast = AlphaBetaSearch(2).find_best_move(board)
        assert plain.score == fast.score
        board.make_move(fast.move)


# ------------------------------------------------- complete games via the GUI
def assert_game_state_is_consistent(window):
    game = window.game
    assert_consistent(game.board)
    captured = sum(len(pieces) for pieces in game.captured.values())
    on_board = len(list(game.board.pieces()))
    # A promotion swaps a pawn for another piece, so the count is unaffected:
    # every piece is either still on the board or was captured, never both or neither.
    assert on_board + captured == START_PIECES


@pytest.mark.parametrize("human_colour", [chess.WHITE, chess.BLACK])
def test_complete_game_played_through_the_gui(human_colour):
    """A 'human' clicking random legal moves against the AI, until the game ends."""
    rng = random.Random(7)
    window = make_gui(ai_depth=1, human_color=human_colour)
    try:
        wait_for_ai(window)                      # AI opens when the human plays Black
        while not window.game.is_over and len(window.game.board.move_stack) < 200:
            assert window.game.is_human_turn
            click_move(window, rng.choice(window.game.board.legal_moves()))
            wait_for_ai(window)
            window.draw()                        # every position must also draw
        assert_game_state_is_consistent(window)
        if window.game.is_over:
            assert window.game.status_text() != ""
            assert not window.worker.busy and not window.game.is_ai_turn
    finally:
        window.worker.cancel()


def test_restart_in_the_middle_of_a_game_then_play_on():
    rng = random.Random(3)
    window = make_gui(ai_depth=1)
    try:
        for _ in range(3):
            click_move(window, rng.choice(window.game.board.legal_moves()))
            wait_for_ai(window)
        assert len(window.game.board.move_stack) == 6
        click_button(window, "new_game")
        assert window.game.board.move_stack == [] and window.game.is_human_turn
        click_move(window, window.game.board.move_from_uci("d2d4"))
        wait_for_ai(window)
        assert len(window.game.board.move_stack) == 2
        assert_game_state_is_consistent(window)
    finally:
        window.worker.cancel()


def test_every_difficulty_level_produces_legal_replies():
    window = make_gui(ai_depth=1)
    try:
        for depth in (1, 2, 3):
            click_button(window, f"depth_{depth}")
            assert window.game.ai_player.depth == depth
            move = window.game.board.move_from_uci(
                "e2e4" if window.game.board.turn == chess.WHITE else "e7e5")
            click_move(window, move)
            wait_for_ai(window)
            assert window.game.last_search.depth == depth    # the AI used the chosen depth
            window.game.new_game()
    finally:
        window.worker.cancel()


# ------------------------------------------------------------- command line
def run_main(*args):
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               PYGAME_HIDE_SUPPORT_PROMPT="1")
    return subprocess.run([sys.executable, "main.py", *args], cwd=PROJECT_ROOT, env=env,
                          capture_output=True, text=True, timeout=60)


def test_main_help_lists_the_options():
    result = run_main("--help")
    assert result.returncode == 0
    assert "--depth" in result.stdout and "--black" in result.stdout


@pytest.mark.parametrize("bad_depth", ["0", "9", "abc"])
def test_main_rejects_an_invalid_depth(bad_depth):
    result = run_main("--depth", bad_depth)
    assert result.returncode == 2 and "invalid" in result.stderr.lower()
