"""Transposition table: a cache of positions the search has already analysed.

The same position can be reached by different move orders (1.Nf3 Nf6 2.Nc3 ...
or 1.Nc3 Nf6 2.Nf3 ...). Without a cache the search re-evaluates it every time.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional

import chess


class Bound(Enum):
    EXACT = "exact"   # score is the true minimax value
    LOWER = "lower"   # true value is >= score (search was cut off: beta cutoff)
    UPPER = "upper"   # true value is <= score (no move raised alpha)


@dataclass(frozen=True)
class TableEntry:
    depth: int                       # plies that were searched below this position
    score: float
    bound: Bound
    best_move: Optional[chess.Move]  # reused later to order moves


class TranspositionTable:
    """Dictionary keyed by `ChessBoard.position_key` with a size limit."""

    def __init__(self, max_entries: int = 1_000_000) -> None:
        self._entries: Dict[int, TableEntry] = {}
        self._max_entries = max_entries
        self.hits = 0

    def get(self, key: int) -> Optional[TableEntry]:
        entry = self._entries.get(key)
        if entry is not None:
            self.hits += 1
        return entry

    def store(self, key: int, entry: TableEntry) -> None:
        if len(self._entries) >= self._max_entries and key not in self._entries:
            self._entries.clear()    # simplest replacement policy: start over
        self._entries[key] = entry

    def clear(self) -> None:
        self._entries.clear()
        self.hits = 0

    def __len__(self) -> int:
        return len(self._entries)
