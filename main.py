"""Entry point:  python main.py [--depth N] [--black]"""

import argparse

import chess

from game.game_manager import GameManager
from gui.chess_gui import ChessGUI
from utils.constants import DEFAULT_SEARCH_DEPTH, MAX_SEARCH_DEPTH, MIN_SEARCH_DEPTH


def main() -> None:
    parser = argparse.ArgumentParser(description="Play chess against a Minimax AI.")
    parser.add_argument("--depth", type=int, default=DEFAULT_SEARCH_DEPTH,
                        choices=range(MIN_SEARCH_DEPTH, MAX_SEARCH_DEPTH + 1),
                        help="AI search depth (difficulty), default %(default)s")
    parser.add_argument("--black", action="store_true", help="play as Black")
    args = parser.parse_args()
    game = GameManager(human_color=chess.BLACK if args.black else chess.WHITE,
                       ai_depth=args.depth)
    ChessGUI(game).run()


if __name__ == "__main__":
    main()
