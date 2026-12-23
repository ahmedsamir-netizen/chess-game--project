"""Phase 2 tests: board representation and basic wrapper behaviour.
(Full rule coverage - castling, en passant, draws - arrives in Phase 3.)"""

import chess
import pytest

from game.board import ChessBoard, GameStatus, IllegalMoveError

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def test_initial_position():
    board = ChessBoard()
    assert board.fen == START_FEN
    assert board.turn == chess.WHITE
    assert len(list(board.pieces())) == 32
    assert board.status() is GameStatus.ONGOING


def test_initial_legal_move_count():
    assert len(ChessBoard().legal_moves()) == 20  # 16 pawn + 4 knight moves


def test_make_and_undo_restores_position():
    board = ChessBoard()
    board.make_move(board.move_from_uci("e2e4"))
    assert board.turn == chess.BLACK
    assert board.piece_at(chess.E4).piece_type == chess.PAWN
    board.undo_move()
    assert board.fen == START_FEN


def test_illegal_move_is_rejected_and_board_unchanged():
    board = ChessBoard()
    with pytest.raises(IllegalMoveError):
        board.make_move(chess.Move.from_uci("e2e5"))  # pawn cannot jump 3
    assert board.fen == START_FEN


@pytest.mark.parametrize("text", ["", "hello", "e2e9", "e7e5"])  # last: wrong side
def test_bad_text_input_is_rejected(text):
    with pytest.raises(IllegalMoveError):
        ChessBoard().move_from_uci(text)


def test_move_from_squares():
    board = ChessBoard()
    move = board.move_from_squares(chess.G1, chess.F3)
    board.make_move(move)
    assert board.piece_at(chess.F3).piece_type == chess.KNIGHT


def test_legal_moves_from_square():
    moves = ChessBoard().legal_moves_from(chess.E2)
    assert {m.uci() for m in moves} == {"e2e3", "e2e4"}


def test_copy_is_independent():
    board = ChessBoard()
    clone = board.copy()
    clone.make_move(clone.move_from_uci("d2d4"))
    assert board.fen == START_FEN
    assert clone.fen != START_FEN


def test_fen_loading_and_promotion_detection():
    board = ChessBoard("8/P6k/8/8/8/8/8/K7 w - - 0 1")
    assert board.is_promotion(chess.A7, chess.A8)
    with pytest.raises(IllegalMoveError):  # promotion piece missing
        board.move_from_squares(chess.A7, chess.A8)
    board.make_move(board.move_from_squares(chess.A7, chess.A8, chess.QUEEN))
    assert board.piece_at(chess.A8).piece_type == chess.QUEEN


def test_fools_mate_is_checkmate_and_black_wins():
    board = ChessBoard()
    for uci in ["f2f3", "e7e5", "g2g4", "d8h4"]:
        board.make_move(board.move_from_uci(uci))
    assert board.status() is GameStatus.CHECKMATE
    assert board.winner() == chess.BLACK
    assert board.is_game_over()


def test_board_can_be_printed():
    text = str(ChessBoard())
    assert text.count("\n") == 7 and "r n b q k b n r" in text
