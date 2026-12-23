"""Phase 3 tests: check, checkmate, stalemate, draws and turn management."""

import chess
import pytest

from game.board import ChessBoard, GameStatus
from tests.helpers import play


# --------------------------------------------------------------- check / mate
def test_check_is_detected():
    board = ChessBoard("4r3/8/8/8/8/8/8/4K2k w - - 0 1")
    assert board.is_check()
    assert board.status() is GameStatus.ONGOING


def test_scholars_mate_white_wins():
    board = play(ChessBoard(), "e2e4", "e7e5", "d1h5", "b8c6", "f1c4", "g8f6", "h5f7")
    assert board.status() is GameStatus.CHECKMATE
    assert board.winner() == chess.WHITE
    assert board.legal_moves() == []


def test_back_rank_mate():
    board = ChessBoard("6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1")
    play(board, "a1a8")
    assert board.status() is GameStatus.CHECKMATE
    assert board.winner() == chess.WHITE


def test_check_with_an_escape_is_not_mate():
    board = ChessBoard("4k3/8/8/8/8/8/8/R3K3 w - - 0 1")
    play(board, "a1a8")                      # check along the 8th rank...
    assert board.is_check()
    assert board.status() is GameStatus.ONGOING   # ...but the king can step away
    assert len(board.legal_moves()) > 0


# ---------------------------------------------------------------- stalemate
def test_stalemate_is_a_draw_with_no_winner():
    board = ChessBoard("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")  # black to move, no legal moves
    assert not board.is_check()
    assert board.legal_moves() == []
    assert board.status() is GameStatus.STALEMATE
    assert board.winner() is None


# ------------------------------------------------------------- draw conditions
@pytest.mark.parametrize("fen", [
    "8/8/4k3/8/8/4K3/8/8 w - - 0 1",          # K vs K
    "8/8/4k3/8/8/4K3/8/5B2 w - - 0 1",        # K+B vs K
    "8/8/4k3/8/8/4K3/8/5N2 w - - 0 1",        # K+N vs K
])
def test_insufficient_material_draws(fen):
    board = ChessBoard(fen)
    assert board.status() is GameStatus.INSUFFICIENT_MATERIAL
    assert board.winner() is None


def test_sufficient_material_is_not_a_draw():
    assert ChessBoard("8/8/4k3/8/8/4K3/8/7R w - - 0 1").status() is GameStatus.ONGOING
    assert ChessBoard("8/8/4k3/8/8/4K3/P7/8 w - - 0 1").status() is GameStatus.ONGOING


def test_fifty_move_rule():
    assert ChessBoard("8/8/4k3/8/8/4K3/8/7R w - - 99 80").status() is GameStatus.ONGOING
    assert ChessBoard("8/8/4k3/8/8/4K3/8/7R w - - 100 80").status() is GameStatus.FIFTY_MOVE_RULE


def test_pawn_move_resets_the_fifty_move_counter():
    board = ChessBoard("8/8/4k3/8/8/4K3/P7/7R w - - 99 80")
    play(board, "a2a4")
    assert board.status() is GameStatus.ONGOING


def test_threefold_repetition():
    board = ChessBoard()
    shuffle = ["g1f3", "g8f6", "f3g1", "f6g8"]
    play(board, *shuffle)                       # start position seen twice
    assert board.status() is GameStatus.ONGOING
    play(board, *shuffle)                       # seen a third time
    assert board.status() is GameStatus.THREEFOLD_REPETITION
    assert board.winner() is None


# ------------------------------------------------------------ turn management
def test_turns_alternate():
    board = ChessBoard()
    assert board.turn == chess.WHITE
    play(board, "e2e4")
    assert board.turn == chess.BLACK
    play(board, "e7e5")
    assert board.turn == chess.WHITE


def test_failed_move_does_not_change_turn():
    board = ChessBoard()
    with pytest.raises(ValueError):
        board.move_from_uci("e2e5")
    assert board.turn == chess.WHITE


def test_undo_restores_turn_and_game_over_state():
    board = play(ChessBoard(), "f2f3", "e7e5", "g2g4", "d8h4")
    assert board.is_game_over()
    board.undo_move()
    assert not board.is_game_over()
    assert board.turn == chess.BLACK
