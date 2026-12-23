"""GameManager: owns one game - the board, the two players, turn handling,
captured pieces and the textual game status. Knows nothing about graphics."""

from typing import Dict, List, Optional

import chess

from ai.alpha_beta import AlphaBetaSearch
from ai.search import SearchResult
from game.board import ChessBoard, GameStatus
from game.players import AIPlayer, HumanPlayer, Player
from utils.constants import DEFAULT_SEARCH_DEPTH, PIECE_VALUES

COLOR_NAMES = {chess.WHITE: "White", chess.BLACK: "Black"}


class GameManager:
    def __init__(self, human_color: chess.Color = chess.WHITE,
                 ai_depth: int = DEFAULT_SEARCH_DEPTH, fen: Optional[str] = None) -> None:
        self._start_fen = fen
        self.ai_player = AIPlayer(AlphaBetaSearch(ai_depth))
        self.human_player = HumanPlayer()
        self.new_game(human_color)

    # ----------------------------------------------------------- lifecycle
    def new_game(self, human_color: Optional[chess.Color] = None) -> None:
        """Reset the position. Optionally choose which side the human plays."""
        if human_color is not None:
            self.human_color = human_color
        self.board = ChessBoard(self._start_fen)
        self.captured: Dict[chess.Color, List[chess.PieceType]] = {
            chess.WHITE: [], chess.BLACK: []}   # pieces captured BY that colour
        self.last_move: Optional[chess.Move] = None
        self.last_search: Optional[SearchResult] = None

    def set_ai_depth(self, depth: int) -> None:
        self.ai_player.depth = depth

    # --------------------------------------------------------------- turns
    @property
    def players(self) -> Dict[chess.Color, Player]:
        return {self.human_color: self.human_player, not self.human_color: self.ai_player}

    @property
    def current_player(self) -> Player:
        return self.players[self.board.turn]

    @property
    def is_human_turn(self) -> bool:
        return not self.is_over and self.current_player.is_human

    @property
    def is_ai_turn(self) -> bool:
        return not self.is_over and not self.current_player.is_human

    def play_move(self, move: chess.Move) -> None:
        """Play a move for whoever is to move. Illegal moves raise IllegalMoveError."""
        if self.is_over:
            raise ValueError("The game is over.")
        captured = self.board.captured_piece(move)   # must be read BEFORE the move
        mover = self.board.turn
        self.board.make_move(move)                   # validates legality
        if captured is not None:
            self.captured[mover].append(captured.piece_type)
        self.last_move = move

    # -------------------------------------------------------------- status
    @property
    def status(self) -> GameStatus:
        return self.board.status()

    @property
    def is_over(self) -> bool:
        return self.board.is_game_over()

    def status_text(self) -> str:
        status = self.status
        if status is GameStatus.CHECKMATE:
            return f"Checkmate - {COLOR_NAMES[self.board.winner()]} wins"
        if status is not GameStatus.ONGOING:
            return status.value
        return "Check!" if self.board.is_check() else ""

    def material_balance(self) -> int:
        """Captured material difference in pawns; positive = White is ahead."""
        total = {color: sum(PIECE_VALUES[p] for p in pieces)
                 for color, pieces in self.captured.items()}
        return round((total[chess.WHITE] - total[chess.BLACK]) / 100)
