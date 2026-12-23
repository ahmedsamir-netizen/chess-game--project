"""Small helpers shared by the test modules (keeps the tests free of repetition)."""

import chess

from game.board import ChessBoard


def play(board: ChessBoard, *ucis: str) -> ChessBoard:
    """Play a sequence of UCI moves (validated by ChessBoard) and return the board."""
    for uci in ucis:
        board.make_move(board.move_from_uci(uci))
    return board


def targets(board: ChessBoard, square: chess.Square) -> set:
    """Set of UCI strings for every legal move of the piece on `square`."""
    return {m.uci() for m in board.legal_moves_from(square)}
