"""Move ordering: look at promising moves first so Alpha-Beta prunes more.

Ordering never changes WHICH score Alpha-Beta finds, only how quickly: a good
move found early makes alpha/beta tight, so the rest of the branch is cut off.

Order used (highest priority first):
  1. the "preferred" move (best move from a previous iteration / the table)
  2. captures, ranked by MVV-LVA (Most Valuable Victim - Least Valuable Attacker):
     capturing a queen with a pawn is tried before capturing a pawn with a queen
  3. promotions
  4. all other (quiet) moves
"""

from typing import List, Optional

import chess

from game.board import ChessBoard
from utils.constants import PIECE_VALUES

PREFERRED_BONUS = 1_000_000
CAPTURE_BONUS = 10_000
PROMOTION_BONUS = 5_000


class MoveOrderer:
    def order(self, board: ChessBoard, moves: List[chess.Move],
              preferred: Optional[chess.Move] = None) -> List[chess.Move]:
        """Return the same moves, best-looking first (sort is stable)."""
        return sorted(moves, key=lambda m: -self._score(board, m, preferred))

    @staticmethod
    def _score(board: ChessBoard, move: chess.Move,
               preferred: Optional[chess.Move]) -> int:
        if move == preferred:
            return PREFERRED_BONUS
        score = 0
        victim = board.captured_piece(move)
        if victim is not None:
            attacker_type = board.piece_at(move.from_square).piece_type
            gain = 10 * PIECE_VALUES[victim.piece_type] - PIECE_VALUES[attacker_type]
            score += CAPTURE_BONUS + gain
        if move.promotion:
            score += PROMOTION_BONUS + PIECE_VALUES[move.promotion]
        return score
