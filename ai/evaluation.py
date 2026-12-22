"""Static evaluation function: "how good is this position?" without searching.

Convention used everywhere in the project (so MAX/MIN are easy to explain):
    score > 0  ->  good for WHITE (the MAX player)
    score < 0  ->  good for BLACK (the MIN player)
    score = 0  ->  equal

Score = material + piece-square bonuses (+ bishop pair).
Checkmate and draws are NOT scored here; the search handles terminal positions.
"""

import chess

from game.board import ChessBoard
from utils.constants import (
    BISHOP_PAIR_BONUS,
    KING_ENDGAME_TABLE,
    KING_MIDDLEGAME_TABLE,
    PIECE_SQUARE_TABLES,
    PIECE_VALUES,
)


class Evaluator:
    """Scores a position from White's point of view."""

    def evaluate(self, board: ChessBoard) -> int:
        pieces = list(board.pieces())
        endgame = self._is_endgame(pieces)
        score = 0
        bishops = {chess.WHITE: 0, chess.BLACK: 0}

        for square, piece in pieces:
            value = PIECE_VALUES[piece.piece_type] + self._positional_bonus(
                piece, square, endgame
            )
            score += value if piece.color == chess.WHITE else -value
            if piece.piece_type == chess.BISHOP:
                bishops[piece.color] += 1

        score += BISHOP_PAIR_BONUS * ((bishops[chess.WHITE] >= 2) - (bishops[chess.BLACK] >= 2))
        return score

    @staticmethod
    def _is_endgame(pieces) -> bool:
        """Simple rule: the endgame starts when no queens are left."""
        return not any(piece.piece_type == chess.QUEEN for _, piece in pieces)

    @staticmethod
    def _positional_bonus(piece: chess.Piece, square: chess.Square, endgame: bool) -> int:
        if piece.piece_type == chess.KING:
            table = KING_ENDGAME_TABLE if endgame else KING_MIDDLEGAME_TABLE
        else:
            table = PIECE_SQUARE_TABLES[piece.piece_type]
        # Tables are printed from White's side (index 0 = a8). A white piece needs
        # the vertical mirror of its square; a black piece reads the table directly.
        index = chess.square_mirror(square) if piece.color == chess.WHITE else square
        return table[index]
