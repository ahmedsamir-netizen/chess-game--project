"""The ORIGINAL Minimax algorithm - deliberately plain (no pruning, no move
ordering, no caching). Optimizations live in ai/alpha_beta.py so the two can be
compared fairly.

Idea: White is MAX (wants the highest score), Black is MIN (wants the lowest).
Every position is scored by recursively assuming BOTH players play their best:

    minimax(position, depth):
        if game over or depth == 0:  return evaluation(position)
        if MAX to move:  return the largest minimax() among all child positions
        if MIN to move:  return the smallest minimax() among all child positions
"""

import math

import chess

from ai.search import SearchAlgorithm
from game.board import ChessBoard


class MinimaxSearch(SearchAlgorithm):
    """Plain depth-limited Minimax."""

    display_name = "Minimax"

    def _choose_move(self, board: ChessBoard) -> tuple:
        # After the root move, the opponent is to move with depth-1 plies left.
        return self._best_root_move(
            board, lambda alpha, beta: self._minimax(board, self.depth - 1))

    def _minimax(self, board: ChessBoard, depth: int) -> float:
        self._count_node()

        leaf = self._leaf_score(board, depth)   # checkmate, draw or search horizon
        if leaf is not None:
            return leaf

        if board.turn == chess.WHITE:            # MAX player
            best = -math.inf
            for move in board.legal_moves():
                board.make_move(move)
                best = max(best, self._minimax(board, depth - 1))
                board.undo_move()
        else:                                    # MIN player
            best = math.inf
            for move in board.legal_moves():
                board.make_move(move)
                best = min(best, self._minimax(board, depth - 1))
                board.undo_move()
        return best
