"""Measure what each optimization buys. Run:  python benchmark.py [max_depth]

Every configuration searches the same positions; we report total nodes visited
and total time, and check that all of them return the same score as Minimax.
"""

import sys

from ai.alpha_beta import AlphaBetaSearch
from ai.minimax import MinimaxSearch
from game.board import ChessBoard

POSITIONS = {
    "opening":    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    "middlegame": "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
    "tactical":   "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
    "endgame":    "8/5pk1/6p1/8/3P4/6P1/5PK1/8 w - - 0 1",
}


def alpha_beta(ordering: bool, table: bool, deepening: bool):
    """A factory: depth -> AlphaBetaSearch with the chosen optimizations."""
    return lambda depth: AlphaBetaSearch(depth, move_ordering=ordering,
                                         transposition_table=table,
                                         iterative_deepening=deepening)


CONFIGS = {
    "Minimax (plain)": MinimaxSearch,
    "Alpha-Beta only": alpha_beta(False, False, False),
    "+ move ordering": alpha_beta(True, False, False),
    "+ transposition table": alpha_beta(True, True, False),
    "+ iterative deepening (all)": alpha_beta(True, True, True),
}


def run(depth: int, include_plain: bool = True) -> None:
    print(f"\nDepth {depth}  (totals over {len(POSITIONS)} positions)")
    print(f"{'configuration':32}{'nodes':>12}{'seconds':>10}{'same score':>12}")
    reference = None
    for name, make in CONFIGS.items():
        if name.startswith("Minimax") and not include_plain:
            continue
        nodes, seconds, scores = 0, 0.0, []
        for fen in POSITIONS.values():
            result = make(depth).find_best_move(ChessBoard(fen))
            nodes += result.nodes
            seconds += result.seconds
            scores.append(result.score)
        reference = reference or scores
        print(f"{name:32}{nodes:>12,}{seconds:>10.2f}{str(scores == reference):>12}")


if __name__ == "__main__":
    top = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for d in range(1, top + 1):
        run(d, include_plain=d <= 3)
