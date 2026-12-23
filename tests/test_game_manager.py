"""Phase 6 tests: GameManager, players and the background AI worker."""

import threading
import time

import chess
import pytest

from ai.search import SearchAlgorithm, SearchCancelled
from game.board import GameStatus, IllegalMoveError
from game.game_manager import GameManager
from game.players import AIPlayer, HumanPlayer
from gui.ai_worker import AIWorker
from ai.alpha_beta import AlphaBetaSearch
from game.board import ChessBoard


def moves(game, *ucis):
    for uci in ucis:
        game.play_move(game.board.move_from_uci(uci))


# ------------------------------------------------------------ game manager
def test_new_game_state():
    game = GameManager()
    assert game.human_color == chess.WHITE
    assert game.is_human_turn and not game.is_ai_turn
    assert game.status is GameStatus.ONGOING
    assert game.captured == {chess.WHITE: [], chess.BLACK: []}
    assert game.last_move is None


def test_turn_passes_to_the_ai_after_a_human_move():
    game = GameManager()
    moves(game, "e2e4")
    assert game.is_ai_turn and not game.is_human_turn
    assert isinstance(game.current_player, AIPlayer)


def test_human_can_play_black():
    game = GameManager(human_color=chess.BLACK)
    assert game.is_ai_turn                      # White (the AI) moves first
    moves(game, "e2e4")
    assert game.is_human_turn
    assert isinstance(game.current_player, HumanPlayer)


def test_captures_are_recorded_for_the_capturing_side():
    game = GameManager()
    moves(game, "e2e4", "d7d5", "e4d5")
    assert game.captured[chess.WHITE] == [chess.PAWN]
    assert game.captured[chess.BLACK] == []


def test_en_passant_capture_is_recorded_as_a_pawn():
    game = GameManager()
    moves(game, "e2e4", "a7a6", "e4e5", "d7d5", "e5d6")
    assert game.captured[chess.WHITE] == [chess.PAWN]


def test_illegal_move_changes_nothing():
    game = GameManager()
    before = game.board.fen
    with pytest.raises(IllegalMoveError):
        game.play_move(chess.Move.from_uci("e2e5"))
    assert game.board.fen == before
    assert game.last_move is None and game.captured[chess.WHITE] == []


def test_no_moves_after_game_over():
    game = GameManager()
    moves(game, "f2f3", "e7e5", "g2g4", "d8h4")
    assert game.is_over and not game.is_human_turn and not game.is_ai_turn
    with pytest.raises(ValueError):
        game.play_move(chess.Move.from_uci("a2a3"))


def test_new_game_resets_everything_and_can_switch_sides():
    game = GameManager()
    moves(game, "e2e4", "d7d5", "e4d5")
    game.new_game(chess.BLACK)
    assert game.board.fen.startswith("rnbqkbnr/pppppppp")
    assert game.captured == {chess.WHITE: [], chess.BLACK: []}
    assert game.human_color == chess.BLACK and game.last_move is None


def test_custom_start_position():
    game = GameManager(fen="8/P6k/8/8/8/8/8/K7 w - - 0 1")
    assert game.board.piece_at(chess.A7).piece_type == chess.PAWN
    game.new_game()
    assert game.board.piece_at(chess.A7) is not None   # restart keeps that position


def test_ai_depth_is_configurable_and_validated():
    game = GameManager(ai_depth=2)
    assert game.ai_player.depth == 2
    game.set_ai_depth(4)
    assert game.ai_player.depth == 4
    with pytest.raises(ValueError):
        game.set_ai_depth(9)


def test_material_balance():
    game = GameManager(fen="4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1")
    moves(game, "e4d5")
    assert game.material_balance() == 9


def test_material_balance_knight_for_bishop_is_even():
    """Regression: floor division made a 10-point difference show as 'ahead by 1'."""
    game = GameManager()
    game.captured[chess.WHITE] = [chess.KNIGHT]
    game.captured[chess.BLACK] = [chess.BISHOP]
    assert game.material_balance() == 0


def test_status_text():
    game = GameManager()
    assert game.status_text() == ""
    moves(game, "f2f3", "e7e5", "g2g4", "d8h4")
    assert game.status_text() == "Checkmate - Black wins"
    game = GameManager(fen="4r3/8/8/8/8/8/8/4K2k w - - 0 1")
    assert game.status_text() == "Check!"
    game = GameManager(fen="7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    assert game.status_text() == GameStatus.STALEMATE.value


# ------------------------------------------------------------------ players
def test_player_kinds():
    assert HumanPlayer().is_human
    assert not AIPlayer(AlphaBetaSearch(1)).is_human


def test_ai_player_chooses_a_legal_move():
    board = ChessBoard()
    result = AIPlayer(AlphaBetaSearch(2)).choose_move(board)
    assert board.is_legal(result.move)


# --------------------------------------------------------------- AI worker
def wait_for(worker, timeout=20):
    deadline = time.time() + timeout
    while time.time() < deadline:
        result = worker.poll()
        if result is not None:
            return result
        time.sleep(0.01)
    raise AssertionError("AI worker did not finish")


def test_worker_returns_a_legal_move_without_touching_the_board():
    board = ChessBoard()
    before = board.fen
    worker = AIWorker()
    worker.start(AIPlayer(AlphaBetaSearch(2)), board)
    assert worker.busy
    result = wait_for(worker)
    assert board.is_legal(result.move) and board.fen == before
    assert not worker.busy


def test_worker_rejects_a_second_search_while_busy():
    worker = AIWorker()
    worker.start(AIPlayer(AlphaBetaSearch(4)), ChessBoard())
    with pytest.raises(RuntimeError):
        worker.start(AIPlayer(AlphaBetaSearch(1)), ChessBoard())
    worker.cancel()


def test_cancel_stops_a_long_search_quickly():
    worker = AIWorker()
    worker.start(AIPlayer(AlphaBetaSearch(5, iterative_deepening=False)), ChessBoard())
    time.sleep(0.05)
    start = time.time()
    worker.cancel()
    assert time.time() - start < 2
    assert not worker.busy and worker.poll() is None


def test_search_raises_when_cancelled_from_another_thread():
    search = AlphaBetaSearch(5, iterative_deepening=False)
    threading.Timer(0.05, search.cancel).start()
    with pytest.raises(SearchCancelled):
        search.find_best_move(ChessBoard())


def test_worker_reports_errors_to_the_caller():
    class Broken(SearchAlgorithm):
        def _choose_move(self, board):
            raise RuntimeError("boom")

    worker = AIWorker()
    worker.start(AIPlayer(Broken(1)), ChessBoard())
    with pytest.raises(RuntimeError, match="boom"):
        wait_for(worker)
    assert not worker.busy
