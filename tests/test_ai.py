"""Phase 4 tests: evaluation function and plain Minimax."""

import chess
import pytest

from ai.evaluation import Evaluator
from ai.minimax import MinimaxSearch
from game.board import ChessBoard
from tests.helpers import play
from utils.constants import (MATE_SCORE, MAX_SEARCH_DEPTH, MIN_SEARCH_DEPTH,
                             PIECE_SQUARE_TABLES, KING_ENDGAME_TABLE,
                             KING_MIDDLEGAME_TABLE)

evaluator = Evaluator()


# --------------------------------------------------------------- evaluation
def test_piece_square_tables_have_64_entries():
    for table in [*PIECE_SQUARE_TABLES.values(), KING_ENDGAME_TABLE, KING_MIDDLEGAME_TABLE]:
        assert len(table) == 64


def test_start_position_is_equal():
    assert evaluator.evaluate(ChessBoard()) == 0


def test_extra_queen_favours_the_owner():
    white_up = ChessBoard("4k3/8/8/8/8/8/8/3QK3 w - - 0 1")
    black_up = ChessBoard("3qk3/8/8/8/8/8/8/4K3 w - - 0 1")
    assert evaluator.evaluate(white_up) > 800
    assert evaluator.evaluate(black_up) < -800


def test_evaluation_is_colour_symmetric():
    """Mirroring the position and swapping colours must negate the score."""
    board = ChessBoard("rnbqkb1r/pppp1ppp/5n2/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3")
    mirrored = ChessBoard(board._board.mirror().fen())
    assert evaluator.evaluate(board) == -evaluator.evaluate(mirrored)


def test_centralised_knight_beats_cornered_knight():
    centre = ChessBoard("4k3/8/8/8/3N4/8/8/4K3 w - - 0 1")
    corner = ChessBoard("4k3/8/8/8/8/8/8/N3K3 w - - 0 1")
    assert evaluator.evaluate(centre) > evaluator.evaluate(corner)


def test_bishop_pair_bonus():
    pair = ChessBoard("4k3/8/8/8/8/8/8/2B1KB2 w - - 0 1")
    single_plus_knight = ChessBoard("4k3/8/8/8/8/8/8/2B1KN2 w - - 0 1")
    assert evaluator.evaluate(pair) > evaluator.evaluate(single_plus_knight)


# ------------------------------------------------------------ minimax: basics
def test_depth_validation():
    for bad in (MIN_SEARCH_DEPTH - 1, MAX_SEARCH_DEPTH + 1):
        with pytest.raises(ValueError):
            MinimaxSearch(depth=bad)
    ai = MinimaxSearch(depth=2)
    ai.depth = 3                      # depth is configurable after creation
    assert ai.depth == 3


def test_returns_a_legal_move_and_leaves_the_board_untouched():
    board = ChessBoard()
    before = board.fen
    result = MinimaxSearch(depth=2).find_best_move(board)
    assert board.is_legal(result.move)
    assert board.fen == before
    assert result.nodes > 0 and result.depth == 2


def test_search_on_finished_game_raises():
    board = play(ChessBoard(), "f2f3", "e7e5", "g2g4", "d8h4")  # fool's mate
    with pytest.raises(ValueError):
        MinimaxSearch(depth=2).find_best_move(board)


def test_deeper_search_visits_more_nodes():
    counts = [MinimaxSearch(depth=d).find_best_move(ChessBoard()).nodes for d in (1, 2, 3)]
    assert counts[0] < counts[1] < counts[2]
    assert counts[0] == 20            # depth 1: exactly the 20 opening moves


# ---------------------------------------------------- minimax: move selection
@pytest.mark.parametrize("depth", [1, 2, 3])
def test_white_finds_mate_in_one(depth):
    board = ChessBoard("6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1")
    result = MinimaxSearch(depth).find_best_move(board)
    assert result.move.uci() == "a1a8"
    assert result.score >= MATE_SCORE         # winning score for White (MAX)


@pytest.mark.parametrize("depth", [1, 2, 3])
def test_black_finds_mate_in_one(depth):
    board = ChessBoard("r3k3/8/8/8/8/8/5PPP/6K1 b - - 0 1")
    result = MinimaxSearch(depth).find_best_move(board)
    assert result.move.uci() == "a8a1"
    assert result.score <= -MATE_SCORE        # winning score for Black (MIN)


def test_finds_forced_mate_in_two():
    """Expected first moves were verified with an independent brute-force solver."""
    board = ChessBoard("6k1/8/8/8/8/8/R7/1R2K3 w - - 0 1")
    result = MinimaxSearch(depth=3).find_best_move(board)
    assert result.move.uci() in {"a2a7", "b1b7"}
    assert result.score >= MATE_SCORE


def test_prefers_the_fastest_mate():
    """At depth 3 a mate in 1 must score higher than the same mate found later."""
    board = ChessBoard("6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1")
    result = MinimaxSearch(depth=3).find_best_move(board)
    assert result.move.uci() == "a1a8"
    assert result.score > MATE_SCORE          # speed bonus: depth left after the mate


def test_captures_a_free_queen():
    board = ChessBoard("4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1")
    assert MinimaxSearch(depth=2).find_best_move(board).move.uci() == "e4d5"


def test_does_not_take_a_poisoned_pawn():
    board = ChessBoard("4k3/8/4p3/3p4/8/8/8/3QK3 w - - 0 1")  # Qxd5 exd5 loses the queen
    assert MinimaxSearch(depth=2).find_best_move(board).move.uci() != "d1d5"


def test_avoids_stalemating_when_winning():
    board = ChessBoard("7k/5Q2/8/8/8/8/8/K7 w - - 0 1")
    result = MinimaxSearch(depth=2).find_best_move(board)
    board.make_move(result.move)
    assert not board.is_game_over() or board.winner() == chess.WHITE
    assert result.score > 500


def test_black_picks_the_lowest_score():
    """Black (MIN) must capture a free queen too."""
    board = ChessBoard("4k3/8/8/8/r3Q3/8/8/4K3 b - - 0 1")
    assert MinimaxSearch(depth=2).find_best_move(board).move.uci() == "a4e4"
