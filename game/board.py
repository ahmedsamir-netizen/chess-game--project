"""Board representation and rule enforcement.

`ChessBoard` is a thin wrapper around `chess.Board` (python-chess). The library
supplies the *rules* (legal move generation, castling, en passant, promotion,
check/checkmate/stalemate, draw detection). Everything the rest of the project
needs is exposed here, so no other module touches the library's board directly
except through this class. The AI decision-making is NOT in this file.

State representation (what the library stores for us):
  * piece placement on 64 squares (bitboards internally)
  * side to move
  * castling rights for both sides
  * en-passant target square
  * half-move clock (50-move rule) and full-move number
  * move stack (needed for undo and threefold-repetition detection)
"""

from enum import Enum
from typing import Iterator, List, Optional

import chess
import chess.polyglot


class IllegalMoveError(ValueError):
    """Raised when a move that is not legal in the current position is played."""


class GameStatus(Enum):
    ONGOING = "Game in progress"
    CHECKMATE = "Checkmate"
    STALEMATE = "Draw by stalemate"
    INSUFFICIENT_MATERIAL = "Draw by insufficient material"
    FIFTY_MOVE_RULE = "Draw by the fifty-move rule"
    THREEFOLD_REPETITION = "Draw by threefold repetition"


class ChessBoard:
    """A chess position plus the operations needed to play and search it."""

    def __init__(self, fen: Optional[str] = None) -> None:
        self._board = chess.Board(fen) if fen else chess.Board()

    # ------------------------------------------------------------------ state
    @property
    def turn(self) -> chess.Color:
        """chess.WHITE or chess.BLACK: the side to move."""
        return self._board.turn

    @property
    def fen(self) -> str:
        """Full position as a FEN string (handy for tests, saving, debugging)."""
        return self._board.fen()

    @property
    def position_key(self) -> int:
        """Zobrist hash identifying the position (pieces, turn, castling, en passant).
        Used by the transposition table; two equal positions give equal keys."""
        return chess.polyglot.zobrist_hash(self._board)

    @property
    def move_stack(self) -> List[chess.Move]:
        return list(self._board.move_stack)

    def piece_at(self, square: chess.Square) -> Optional[chess.Piece]:
        return self._board.piece_at(square)

    def pieces(self) -> Iterator[tuple]:
        """Yield (square, piece) for every piece on the board."""
        for square, piece in self._board.piece_map().items():
            yield square, piece

    def copy(self) -> "ChessBoard":
        """Independent copy (the AI can experiment without touching the game)."""
        clone = ChessBoard()
        clone._board = self._board.copy()
        return clone

    # ------------------------------------------------------------ legal moves
    def legal_moves(self) -> List[chess.Move]:
        """All legal moves for the side to move."""
        return list(self._board.legal_moves)

    def legal_moves_from(self, square: chess.Square) -> List[chess.Move]:
        """Legal moves of the piece on `square` (used for GUI highlighting)."""
        return [m for m in self._board.legal_moves if m.from_square == square]

    def is_legal(self, move: chess.Move) -> bool:
        return self._board.is_legal(move)

    def move_from_squares(
        self,
        from_square: chess.Square,
        to_square: chess.Square,
        promotion: Optional[chess.PieceType] = None,
    ) -> chess.Move:
        """Build a validated Move from two clicked squares.

        Raises IllegalMoveError if the move is not legal, or if it is a pawn
        promotion and no `promotion` piece was supplied.
        """
        if self.is_promotion(from_square, to_square) and promotion is None:
            raise IllegalMoveError("Promotion piece must be chosen.")
        move = chess.Move(from_square, to_square, promotion)
        if not self._board.is_legal(move):
            raise IllegalMoveError(f"Illegal move: {move.uci()}")
        return move

    def move_from_uci(self, text: str) -> chess.Move:
        """Parse and validate user text such as 'e2e4' or 'e7e8q'."""
        try:
            move = chess.Move.from_uci(text.strip().lower())
        except ValueError:
            raise IllegalMoveError(f"Invalid move format: {text!r}") from None
        if not self._board.is_legal(move):
            raise IllegalMoveError(f"Illegal move: {text!r}")
        return move

    def is_promotion(self, from_square: chess.Square, to_square: chess.Square) -> bool:
        """True if a pawn moving from -> to reaches the last rank."""
        piece = self._board.piece_at(from_square)
        if piece is None or piece.piece_type != chess.PAWN:
            return False
        return chess.square_rank(to_square) in (0, 7)

    # ------------------------------------------------------------ make / undo
    def make_move(self, move: chess.Move) -> None:
        """Play a move. Illegal moves are rejected, never executed."""
        if not self._board.is_legal(move):
            raise IllegalMoveError(f"Illegal move: {move.uci()}")
        self._board.push(move)

    def undo_move(self) -> chess.Move:
        """Take back the last move (essential for the search algorithm)."""
        return self._board.pop()

    def is_capture(self, move: chess.Move) -> bool:
        return self._board.is_capture(move)

    def captured_piece(self, move: chess.Move) -> Optional[chess.Piece]:
        """The piece `move` would capture (handles en passant), or None."""
        if not self._board.is_capture(move):
            return None
        if self._board.is_en_passant(move):
            return chess.Piece(chess.PAWN, not self._board.turn)
        return self._board.piece_at(move.to_square)

    def king_square(self, color: chess.Color) -> Optional[chess.Square]:
        return self._board.king(color)

    # ---------------------------------------------------------- game outcome
    def is_check(self) -> bool:
        return self._board.is_check()

    def status(self) -> GameStatus:
        """Classify the current position (checked in a fixed priority order)."""
        if self._board.is_checkmate():
            return GameStatus.CHECKMATE
        if self._board.is_stalemate():
            return GameStatus.STALEMATE
        if self._board.is_insufficient_material():
            return GameStatus.INSUFFICIENT_MATERIAL
        if self._board.halfmove_clock >= 100:  # 100 half-moves = 50 full moves
            return GameStatus.FIFTY_MOVE_RULE
        if self._board.is_repetition(3):
            return GameStatus.THREEFOLD_REPETITION
        return GameStatus.ONGOING

    def is_game_over(self) -> bool:
        return self.status() is not GameStatus.ONGOING

    def winner(self) -> Optional[chess.Color]:
        """The winning colour, or None for a draw / unfinished game."""
        if self.status() is GameStatus.CHECKMATE:
            return not self._board.turn  # side to move has been mated
        return None

    def __str__(self) -> str:
        return str(self._board)
