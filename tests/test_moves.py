"""Phase 3 tests: piece movement and special moves."""

import chess
import pytest

from game.board import ChessBoard, IllegalMoveError
from tests.helpers import play, targets


# --------------------------------------------------------- basic piece movement
def test_knight_moves_from_centre():
    board = ChessBoard("8/8/8/3N4/8/8/8/K6k w - - 0 1")
    assert len(targets(board, chess.D5)) == 8


def test_bishop_slides_diagonally_and_stops_at_blockers():
    board = ChessBoard("8/8/8/3B4/8/1P6/8/K6k w - - 0 1")
    moves = targets(board, chess.D5)
    assert "d5a8" in moves and "d5g8" in moves
    assert "d5b3" not in moves and "d5a2" not in moves  # own pawn blocks


def test_rook_moves_orthogonally():
    board = ChessBoard("8/8/8/3R4/8/8/8/K6k w - - 0 1")
    assert len(targets(board, chess.D5)) == 14


def test_queen_combines_rook_and_bishop():
    board = ChessBoard("8/8/8/3Q4/8/8/8/K6k w - - 0 1")
    assert len(targets(board, chess.D5)) == 27


def test_king_moves_one_square_but_not_into_attack():
    board = ChessBoard("8/8/8/8/8/8/r7/4K2k w - - 0 1")  # rook controls rank 2
    moves = targets(board, chess.E1)
    assert moves == {"e1d1", "e1f1"}


def test_pawn_single_double_and_diagonal_capture():
    board = ChessBoard("8/8/8/8/8/3p4/4P3/K6k w - - 0 1")
    assert targets(board, chess.E2) == {"e2e3", "e2e4", "e2d3"}


def test_pawn_cannot_move_forward_onto_a_piece():
    board = ChessBoard("8/8/8/8/8/4p3/4P3/K6k w - - 0 1")
    assert targets(board, chess.E2) == set()


def test_capture_removes_enemy_piece():
    board = ChessBoard("8/8/8/3p4/4P3/8/8/K6k w - - 0 1")
    play(board, "e4d5")
    assert board.piece_at(chess.D5).color == chess.WHITE
    assert len(list(board.pieces())) == 3


def test_cannot_capture_own_piece():
    board = ChessBoard("8/8/8/8/8/8/R7/R3K2k w - - 0 1")
    assert "a1a2" not in targets(board, chess.A1)


# ------------------------------------------------------------------- illegal moves
def test_cannot_move_opponents_piece():
    with pytest.raises(IllegalMoveError):
        play(ChessBoard(), "e7e5")


def test_cannot_move_from_empty_square():
    with pytest.raises(IllegalMoveError):
        play(ChessBoard(), "e4e5")


def test_cannot_jump_over_pieces_with_a_rook():
    with pytest.raises(IllegalMoveError):
        play(ChessBoard(), "a1a3")


def test_pinned_piece_cannot_leave_the_pin_line():
    board = ChessBoard("4r3/8/8/8/8/8/4B3/4K2k w - - 0 1")  # bishop pinned on e-file
    assert targets(board, chess.E2) == set()


def test_must_resolve_check():
    board = ChessBoard("4r3/8/8/8/8/8/8/R3K2k w - - 0 1")  # white king in check
    moves = {m.uci() for m in board.legal_moves()}
    assert "a1a2" not in moves                 # ignoring the check is illegal
    assert {"e1d1", "e1f1", "e1d2", "e1f2"} <= moves  # stepping out of the file works


# ---------------------------------------------------------------------- castling
CASTLE_FEN = "r3k2r/8/8/8/8/8/8/R3K2R {} KQkq - 0 1"


def test_kingside_castling():
    board = ChessBoard(CASTLE_FEN.format("w"))
    play(board, "e1g1")
    assert board.piece_at(chess.G1).piece_type == chess.KING
    assert board.piece_at(chess.F1).piece_type == chess.ROOK


def test_queenside_castling():
    board = ChessBoard(CASTLE_FEN.format("w"))
    play(board, "e1c1")
    assert board.piece_at(chess.C1).piece_type == chess.KING
    assert board.piece_at(chess.D1).piece_type == chess.ROOK


def test_black_can_castle_too():
    board = ChessBoard(CASTLE_FEN.format("b"))
    play(board, "e8g8")
    assert board.piece_at(chess.F8).piece_type == chess.ROOK


def test_cannot_castle_through_an_attacked_square():
    board = ChessBoard("4k3/8/8/8/8/8/5r2/4K2R w K - 0 1")  # rook attacks f1
    assert "e1g1" not in targets(board, chess.E1)


def test_cannot_castle_out_of_check():
    board = ChessBoard("4k3/8/8/8/8/8/4r3/4K2R w K - 0 1")
    assert "e1g1" not in targets(board, chess.E1)


def test_cannot_castle_with_a_piece_in_between():
    board = ChessBoard("4k3/8/8/8/8/8/8/R2QK2R w KQ - 0 1")
    assert "e1c1" not in targets(board, chess.E1)
    assert "e1g1" in targets(board, chess.E1)


def test_castling_rights_lost_after_king_moves():
    board = ChessBoard(CASTLE_FEN.format("w"))
    play(board, "e1e2", "a8a7", "e2e1", "a7a8")  # king back home
    assert "e1g1" not in targets(board, chess.E1)
    assert "e1c1" not in targets(board, chess.E1)


def test_castling_rights_lost_after_rook_moves():
    board = ChessBoard(CASTLE_FEN.format("w"))
    play(board, "h1h2", "a8a7", "h2h1", "a7a8")
    assert "e1g1" not in targets(board, chess.E1)
    assert "e1c1" in targets(board, chess.E1)  # the other rook never moved


# --------------------------------------------------------------------- en passant
def test_en_passant_capture_removes_the_passed_pawn():
    board = ChessBoard()
    play(board, "e2e4", "a7a6", "e4e5", "d7d5")
    assert "e5d6" in targets(board, chess.E5)
    play(board, "e5d6")
    assert board.piece_at(chess.D5) is None       # captured pawn is gone
    assert board.piece_at(chess.D6).color == chess.WHITE


def test_en_passant_only_available_immediately():
    board = ChessBoard()
    play(board, "e2e4", "a7a6", "e4e5", "d7d5", "h2h3", "h7h6")
    assert "e5d6" not in targets(board, chess.E5)


def test_en_passant_not_allowed_after_single_steps():
    board = ChessBoard()
    play(board, "e2e4", "a7a6", "e4e5", "d7d6", "h2h3", "d6d5")
    assert "e5d6" not in targets(board, chess.E5)


# --------------------------------------------------------------------- promotion
@pytest.mark.parametrize("piece", [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT])
def test_all_four_promotion_choices(piece):
    board = ChessBoard("8/P6k/8/8/8/8/8/K7 w - - 0 1")
    board.make_move(board.move_from_squares(chess.A7, chess.A8, piece))
    assert board.piece_at(chess.A8).piece_type == piece
    assert board.piece_at(chess.A8).color == chess.WHITE


def test_black_pawn_promotes_on_rank_one():
    board = ChessBoard("K7/8/8/8/8/8/p6k/8 b - - 0 1")
    play(board, "a2a1q")
    assert board.piece_at(chess.A1).piece_type == chess.QUEEN


def test_promotion_by_capture():
    board = ChessBoard("1r5k/P7/8/8/8/8/8/K7 w - - 0 1")
    play(board, "a7b8q")
    assert board.piece_at(chess.B8).piece_type == chess.QUEEN


def test_pawn_move_to_last_rank_without_piece_is_illegal():
    board = ChessBoard("8/P6k/8/8/8/8/8/K7 w - - 0 1")
    with pytest.raises(IllegalMoveError):
        board.make_move(chess.Move(chess.A7, chess.A8))
    with pytest.raises(IllegalMoveError):
        board.move_from_uci("a7a8")
    assert board.piece_at(chess.A7).piece_type == chess.PAWN  # nothing changed


def test_cannot_promote_to_king_or_pawn():
    board = ChessBoard("8/P6k/8/8/8/8/8/K7 w - - 0 1")
    for piece in (chess.KING, chess.PAWN):
        with pytest.raises(IllegalMoveError):
            board.move_from_squares(chess.A7, chess.A8, piece)
