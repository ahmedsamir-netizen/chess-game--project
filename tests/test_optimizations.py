"""Phase 5 tests: Alpha-Beta, move ordering, transposition table, iterative deepening.

Main correctness property: every optimized configuration must return exactly
the same score as plain Minimax (optimizations change speed, never the result).
"""

import itertools
from functools import lru_cache

import chess
import pytest

from ai.alpha_beta import AlphaBetaSearch
from ai.minimax import MinimaxSearch
from ai.move_ordering import MoveOrderer
from ai.transposition_table import Bound, TableEntry, TranspositionTable
from game.board import ChessBoard
from utils.constants import MATE_SCORE

MIDDLEGAME = "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4"
POSITIONS = [
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",          # opening
    MIDDLEGAME,
    "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2",    # Black to move
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",  # tactical
    "8/5pk1/6p1/8/3P4/6P1/5PK1/8 w - - 0 1",                             # endgame
    "6k1/8/8/8/8/8/R7/1R2K3 w - - 0 1",                                  # mate in 2
]
# every on/off combination of the three optional optimizations
FLAGS = list(itertools.product([False, True], repeat=3))


@lru_cache(maxsize=None)
def minimax_reference(fen: str, depth: int = 3):
    return MinimaxSearch(depth).find_best_move(ChessBoard(fen))


def alpha_beta(depth, ordering=True, table=True, deepening=True):
    return AlphaBetaSearch(depth, move_ordering=ordering, transposition_table=table,
                           iterative_deepening=deepening)


# --------------------------------------------------- same result as Minimax
@pytest.mark.parametrize("fen", POSITIONS)
@pytest.mark.parametrize("ordering,table,deepening", FLAGS)
def test_alpha_beta_matches_minimax_score(fen, ordering, table, deepening):
    expected = minimax_reference(fen)
    result = alpha_beta(3, ordering, table, deepening).find_best_move(ChessBoard(fen))
    assert result.score == expected.score


@pytest.mark.parametrize("fen", POSITIONS)
def test_chosen_move_really_has_the_best_score(fen):
    """The move may differ from Minimax's when several moves tie, but searching
    it with plain Minimax must give the optimal score."""
    board = ChessBoard(fen)
    result = alpha_beta(3).find_best_move(board)
    board.make_move(result.move)
    assert MinimaxSearch(3)._minimax(board, 2) == minimax_reference(fen).score


# ------------------------------------------------------- tactical behaviour
def test_alpha_beta_finds_mate_in_two():
    result = alpha_beta(3).find_best_move(ChessBoard("6k1/8/8/8/8/8/R7/1R2K3 w - - 0 1"))
    assert result.move.uci() in {"a2a7", "b1b7"}
    assert result.score >= MATE_SCORE


def test_alpha_beta_black_finds_mate_in_one():
    result = alpha_beta(2).find_best_move(ChessBoard("r3k3/8/8/8/8/8/5PPP/6K1 b - - 0 1"))
    assert result.move.uci() == "a8a1"
    assert result.score <= -MATE_SCORE


def test_alpha_beta_leaves_board_untouched():
    board = ChessBoard(MIDDLEGAME)
    alpha_beta(3).find_best_move(board)
    assert board.fen == MIDDLEGAME


# ------------------------------------------------ the optimizations really help
def test_alpha_beta_visits_far_fewer_nodes_than_minimax():
    plain = minimax_reference(MIDDLEGAME)
    pruned = alpha_beta(3, ordering=False, table=False, deepening=False).find_best_move(
        ChessBoard(MIDDLEGAME))
    assert pruned.nodes < plain.nodes / 3


def test_move_ordering_reduces_nodes():
    kwargs = dict(table=False, deepening=False)
    without = alpha_beta(3, ordering=False, **kwargs).find_best_move(ChessBoard(MIDDLEGAME))
    with_ordering = alpha_beta(3, ordering=True, **kwargs).find_best_move(ChessBoard(MIDDLEGAME))
    assert with_ordering.nodes < without.nodes


def test_transposition_table_is_filled_and_reduces_nodes():
    """Regression test: an empty table is falsy, which once stopped it storing anything."""
    kwargs = dict(ordering=True, deepening=False)
    no_table = alpha_beta(4, table=False, **kwargs).find_best_move(ChessBoard(MIDDLEGAME))
    with_table_search = alpha_beta(4, table=True, **kwargs)
    with_table = with_table_search.find_best_move(ChessBoard(MIDDLEGAME))
    assert len(with_table_search.table) > 0
    assert with_table_search.table.hits > 0
    assert with_table.score == no_table.score
    assert with_table.nodes < no_table.nodes


def test_deeper_alpha_beta_search_still_works_at_depth_four():
    result = alpha_beta(4).find_best_move(ChessBoard(MIDDLEGAME))
    assert result.depth == 4 and result.nodes > 0


# ------------------------------------------------------------- move ordering
def board_and_moves(fen):
    board = ChessBoard(fen)
    return board, board.legal_moves()


def test_ordering_returns_the_same_moves():
    board, moves = board_and_moves(MIDDLEGAME)
    ordered = MoveOrderer().order(board, moves)
    assert sorted(m.uci() for m in ordered) == sorted(m.uci() for m in moves)


def test_captures_come_before_quiet_moves():
    board, moves = board_and_moves("4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1")
    ordered = MoveOrderer().order(board, moves)
    assert ordered[0].uci() == "e4d5"


def test_most_valuable_victim_least_valuable_attacker():
    # pawn and queen can both capture: take the queen with the pawn first
    board, moves = board_and_moves("4k3/8/8/3q1p2/4P3/8/8/3QK3 w - - 0 1")
    ordered = [m.uci() for m in MoveOrderer().order(board, moves)]
    assert ordered.index("e4d5") < ordered.index("e4f5")   # queen victim before pawn victim
    assert ordered.index("e4d5") < ordered.index("d1d5")   # pawn attacker before queen attacker


def test_promotions_come_before_quiet_moves():
    board, moves = board_and_moves("8/P6k/8/8/8/8/8/K7 w - - 0 1")
    ordered = MoveOrderer().order(board, moves)
    assert ordered[0].uci() == "a7a8q"


def test_preferred_move_goes_first():
    board, moves = board_and_moves(MIDDLEGAME)
    preferred = chess.Move.from_uci("a2a3")
    assert MoveOrderer().order(board, moves, preferred)[0] == preferred


def test_en_passant_is_treated_as_a_capture():
    board = ChessBoard("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2")
    ordered = MoveOrderer().order(board, board.legal_moves())
    assert ordered[0].uci() == "e5d6"


# ----------------------------------------------------- transposition table
def entry(depth=2, score=10.0, bound=Bound.EXACT):
    return TableEntry(depth, score, bound, None)


def test_table_store_and_get():
    table = TranspositionTable()
    assert table.get(42) is None
    table.store(42, entry())
    assert table.get(42).score == 10.0
    assert table.hits == 1


def test_table_is_bounded():
    table = TranspositionTable(max_entries=3)
    for key in range(10):
        table.store(key, entry())
    assert len(table) <= 3


def test_table_clear():
    table = TranspositionTable()
    table.store(1, entry())
    table.clear()
    assert len(table) == 0 and table.hits == 0


def test_equal_positions_have_equal_keys():
    a, b = ChessBoard(), ChessBoard()
    for uci in ("g1f3", "g8f6", "b1c3"):
        a.make_move(a.move_from_uci(uci))
    for uci in ("b1c3", "g8f6", "g1f3"):        # same position, different move order
        b.make_move(b.move_from_uci(uci))
    assert a.position_key == b.position_key
    assert a.position_key != ChessBoard().position_key
