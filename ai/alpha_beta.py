"""Minimax + OPTIMIZATIONS. Each optimization can be switched off, so the
benchmark (and the report) can measure exactly what every one of them buys.

1. Alpha-Beta pruning   - always on; skips branches that cannot change the result.
                          Returns exactly the same score as plain Minimax.
2. Move ordering        - try captures/promotions/previous best move first.
3. Transposition table  - remember positions that were already searched.
4. Iterative deepening  - search depth 1, 2, ... N; each pass orders the next.

alpha = best score MAX (White) is already guaranteed on this path
beta  = best score MIN (Black) is already guaranteed on this path
If alpha >= beta, the opponent would never allow this line, so stop searching it.
"""

import math
from typing import List, Optional

import chess

from ai.evaluation import Evaluator
from ai.move_ordering import MoveOrderer
from ai.search import SearchAlgorithm
from ai.transposition_table import Bound, TableEntry, TranspositionTable
from game.board import ChessBoard
from utils.constants import DEFAULT_SEARCH_DEPTH


class AlphaBetaSearch(SearchAlgorithm):
    display_name = "Alpha-Beta"

    def __init__(self, depth: int = DEFAULT_SEARCH_DEPTH,
                 evaluator: Optional[Evaluator] = None, *,
                 move_ordering: bool = True,
                 transposition_table: bool = True,
                 iterative_deepening: bool = True) -> None:
        super().__init__(depth, evaluator)
        self.orderer = MoveOrderer() if move_ordering else None
        self.table = TranspositionTable() if transposition_table else None
        self.iterative_deepening = iterative_deepening

    # ------------------------------------------------------------- root
    def _choose_move(self, board: ChessBoard) -> tuple:
        if self.table is not None:
            self.table.clear()
        depths = range(1, self.depth + 1) if self.iterative_deepening else [self.depth]
        best_move, best_score = None, 0
        for depth in depths:
            # The previous iteration's best move is searched first at the root.
            moves = self._order(board, board.legal_moves(), best_move)
            best_move, best_score = self._best_root_move(
                board,
                lambda alpha, beta, d=depth: self._alpha_beta(board, d - 1, alpha, beta),
                moves,
            )
        return best_move, best_score

    # ---------------------------------------------------------- recursion
    def _alpha_beta(self, board: ChessBoard, depth: int, alpha: float, beta: float) -> float:
        self._count_node()

        leaf = self._leaf_score(board, depth)
        if leaf is not None:
            return leaf

        # --- transposition table lookup
        key, table_move = None, None
        if self.table is not None:
            key = board.position_key
            entry = self.table.get(key)
            if entry:
                table_move = entry.best_move
                # Only trust entries searched to the SAME depth, so scores stay
                # identical to plain Minimax (mate bonus depends on remaining depth).
                if entry.depth == depth:
                    if entry.bound is Bound.EXACT:
                        return entry.score
                    if entry.bound is Bound.LOWER:
                        alpha = max(alpha, entry.score)
                    else:
                        beta = min(beta, entry.score)
                    if alpha >= beta:
                        return entry.score

        original_alpha, original_beta = alpha, beta
        moves = self._order(board, board.legal_moves(), table_move)
        best_move = None

        if board.turn == chess.WHITE:                    # MAX player
            best = -math.inf
            for move in moves:
                board.make_move(move)
                score = self._alpha_beta(board, depth - 1, alpha, beta)
                board.undo_move()
                if score > best:
                    best, best_move = score, move
                alpha = max(alpha, best)
                if alpha >= beta:                        # beta cut-off
                    break
        else:                                            # MIN player
            best = math.inf
            for move in moves:
                board.make_move(move)
                score = self._alpha_beta(board, depth - 1, alpha, beta)
                board.undo_move()
                if score < best:
                    best, best_move = score, move
                beta = min(beta, best)
                if alpha >= beta:                        # alpha cut-off
                    break

        if self.table is not None:
            self.table.store(key, TableEntry(depth, best,
                                             self._bound(best, original_alpha, original_beta),
                                             best_move))
        return best

    # ------------------------------------------------------------ helpers
    def _order(self, board: ChessBoard, moves: List[chess.Move],
               preferred: Optional[chess.Move]) -> List[chess.Move]:
        return self.orderer.order(board, moves, preferred) if self.orderer is not None else moves

    @staticmethod
    def _bound(score: float, alpha: float, beta: float) -> Bound:
        if score <= alpha:
            return Bound.UPPER
        if score >= beta:
            return Bound.LOWER
        return Bound.EXACT
