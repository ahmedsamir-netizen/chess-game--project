"""Common interface for every search algorithm (Minimax, Alpha-Beta, ...).

The GUI and the AIPlayer only know about `SearchAlgorithm.find_best_move`, so any
algorithm can be swapped in without changing the rest of the program.
"""

import math
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, List, Optional

import chess

from ai.evaluation import Evaluator
from game.board import ChessBoard, GameStatus
from utils.constants import (
    DEFAULT_SEARCH_DEPTH,
    DRAW_SCORE,
    MATE_SCORE,
    MAX_SEARCH_DEPTH,
    MIN_SEARCH_DEPTH,
)


class SearchCancelled(Exception):
    """Raised inside a search that was cancelled (e.g. the player pressed New Game)."""


@dataclass(frozen=True)
class SearchResult:
    """What a search returns: the chosen move plus statistics for the report."""
    move: chess.Move
    score: float      # from White's viewpoint
    depth: int
    nodes: int        # positions visited (used to compare algorithms)
    seconds: float


class SearchAlgorithm(ABC):
    """Base class: depth validation, timing, node counting, cancellation, terminal scores."""

    display_name = "Search"

    def __init__(self, depth: int = DEFAULT_SEARCH_DEPTH,
                 evaluator: Optional[Evaluator] = None) -> None:
        self.depth = depth
        self.evaluator = evaluator or Evaluator()
        self.nodes = 0
        self._cancel_event = threading.Event()

    @property
    def depth(self) -> int:
        return self._depth

    @depth.setter
    def depth(self, value: int) -> None:
        if not MIN_SEARCH_DEPTH <= value <= MAX_SEARCH_DEPTH:
            raise ValueError(
                f"Depth must be between {MIN_SEARCH_DEPTH} and {MAX_SEARCH_DEPTH}, got {value}"
            )
        self._depth = value

    # ------------------------------------------------------------ public API
    def find_best_move(self, board: ChessBoard) -> SearchResult:
        """Search and return the best move for the side to move."""
        if board.is_game_over():
            raise ValueError("Cannot search: the game is already over.")
        self.nodes = 0
        self._cancel_event.clear()
        start = time.perf_counter()
        move, score = self._choose_move(board)
        return SearchResult(move, score, self.depth, self.nodes,
                            time.perf_counter() - start)

    def cancel(self) -> None:
        """Ask a running search (possibly in another thread) to stop as soon as possible."""
        self._cancel_event.set()

    def _count_node(self) -> None:
        """Count one visited position; abort if the search was cancelled."""
        self.nodes += 1
        if self._cancel_event.is_set():
            raise SearchCancelled()

    @abstractmethod
    def _choose_move(self, board: ChessBoard) -> tuple:
        """Return (best_move, score). Implemented by each algorithm."""

    # ------------------------------------------------------ shared helpers
    def _best_root_move(self, board: ChessBoard,
                        score_after_move: Callable[[float, float], float],
                        moves: Optional[List[chess.Move]] = None) -> tuple:
        """Try every root move and keep the best one (shared by all algorithms).

        White (MAX) keeps the highest score, Black (MIN) the lowest.
        `score_after_move(alpha, beta)` is called with the move already played;
        plain Minimax ignores the window, Alpha-Beta uses it. The window is
        tightened after each root move, which is what lets later moves be pruned.
        `moves` lets a caller supply its own (ordered) list of root moves.
        """
        maximizing = board.turn == chess.WHITE
        alpha, beta = -math.inf, math.inf
        best_move, best_score = None, -math.inf if maximizing else math.inf
        for move in moves if moves is not None else board.legal_moves():
            board.make_move(move)
            score = score_after_move(alpha, beta)
            board.undo_move()
            if (score > best_score) if maximizing else (score < best_score):
                best_move, best_score = move, score
                if maximizing:
                    alpha = score
                else:
                    beta = score
        return best_move, best_score

    def _leaf_score(self, board: ChessBoard, depth: int) -> Optional[float]:
        """Score of a position where the search must stop, or None to keep searching.

        The search stops when the game is over (checkmate / draw) or when the depth
        limit is reached, where the static evaluation function takes over.
        """
        terminal = self._terminal_score(board, depth)
        if terminal is not None:
            return terminal
        if depth == 0:
            return self.evaluator.evaluate(board)
        return None

    def _terminal_score(self, board: ChessBoard, remaining_depth: int) -> Optional[float]:
        """Score a finished game, or return None if the game continues.

        Checkmate = +/- MATE_SCORE. `remaining_depth` is added so that a mate
        found EARLIER (more depth left) scores higher: the AI prefers the
        quickest win and the slowest loss.
        """
        status = board.status()
        if status is GameStatus.ONGOING:
            return None
        if status is GameStatus.CHECKMATE:
            bonus = MATE_SCORE + remaining_depth
            return bonus if board.winner() == chess.WHITE else -bonus
        return DRAW_SCORE
