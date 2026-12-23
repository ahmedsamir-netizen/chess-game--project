"""Players: who chooses the moves. The GameManager treats both kinds alike."""

from abc import ABC, abstractmethod

from ai.search import SearchAlgorithm, SearchResult
from game.board import ChessBoard


class Player(ABC):
    def __init__(self, name: str) -> None:
        self.name = name

    @property
    @abstractmethod
    def is_human(self) -> bool:
        """Human moves come from the interface; AI moves come from a search."""


class HumanPlayer(Player):
    def __init__(self, name: str = "You") -> None:
        super().__init__(name)

    @property
    def is_human(self) -> bool:
        return True


class AIPlayer(Player):
    """A player whose moves are chosen by a SearchAlgorithm (Minimax / Alpha-Beta)."""

    def __init__(self, search: SearchAlgorithm, name: str = "AI") -> None:
        super().__init__(name)
        self.search = search

    @property
    def is_human(self) -> bool:
        return False

    @property
    def depth(self) -> int:
        return self.search.depth

    @depth.setter
    def depth(self, value: int) -> None:
        self.search.depth = value          # validated by SearchAlgorithm

    def choose_move(self, board: ChessBoard) -> SearchResult:
        return self.search.find_best_move(board)

    def cancel(self) -> None:
        self.search.cancel()
