"""Runs the AI search in a background thread so the window never freezes.

The search works on a COPY of the board, so the GUI can keep drawing the real
one. Results are collected with poll(); results of cancelled searches are dropped.
"""

import threading
from typing import Optional

from ai.search import SearchCancelled, SearchResult
from game.board import ChessBoard
from game.players import AIPlayer


class AIWorker:
    def __init__(self) -> None:
        self._thread: Optional[threading.Thread] = None
        self._player: Optional[AIPlayer] = None
        self._result: Optional[SearchResult] = None
        self._error: Optional[BaseException] = None
        self._lock = threading.Lock()

    @property
    def busy(self) -> bool:
        """True from start() until poll() has handed the result over (or cancel())."""
        return self._thread is not None

    def start(self, player: AIPlayer, board: ChessBoard) -> None:
        if self.busy:
            raise RuntimeError("AIWorker is already searching.")
        self._player = player
        self._result, self._error = None, None
        self._thread = threading.Thread(target=self._run, args=(player, board.copy()),
                                        daemon=True)
        self._thread.start()

    def _run(self, player: AIPlayer, board: ChessBoard) -> None:
        try:
            result = player.choose_move(board)
        except SearchCancelled:
            return
        except Exception as error:          # reported to the GUI thread by poll()
            with self._lock:
                self._error = error
            return
        with self._lock:
            self._result = result

    def poll(self) -> Optional[SearchResult]:
        """The finished result (once), or None while the search is still running."""
        with self._lock:
            result, error = self._result, self._error
        if result is None and error is None:
            return None
        self._thread.join()
        self._thread, self._player, self._result, self._error = None, None, None, None
        if error is not None:
            raise error
        return result

    def cancel(self) -> None:
        """Stop the running search and forget its result."""
        if self._thread is None:
            return
        self._player.cancel()
        self._thread.join()
        self._thread, self._player, self._result = None, None, None
