"""Project-wide constants. Every module imports shared values from here so
numbers such as piece values are defined exactly once (no redundancy)."""

import chess

# ---------------------------------------------------------------- piece values
# Classic "centipawn" values: 100 units = one pawn.
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,  # the king is never captured, so it has no material value
}

# ------------------------------------------------------------------- AI scores
MATE_SCORE = 100_000      # score of a checkmate, from the winner's viewpoint
DRAW_SCORE = 0            # stalemate and every other draw
DEFAULT_SEARCH_DEPTH = 3  # plies (half-moves) the AI looks ahead
MIN_SEARCH_DEPTH = 1
MAX_SEARCH_DEPTH = 5

# --------------------------------------------------------------------- players
WHITE = chess.WHITE
BLACK = chess.BLACK

# ------------------------------------------------------- piece-square tables
# Bonus/penalty (in centipawns) for a piece standing on a given square.
# Each table is written the way a board is printed: first row = rank 8 ... last row = rank 1,
# seen from WHITE's side. For a black piece the same table is read from the other side
# (see Evaluator). They encode simple chess knowledge: control the centre, develop
# knights/bishops, push pawns, castle the king, keep rooks on open files/7th rank.
PAWN_TABLE = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0,
]
KNIGHT_TABLE = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]
BISHOP_TABLE = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]
ROOK_TABLE = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10, 10, 10, 10, 10,  5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     0,  0,  0,  5,  5,  0,  0,  0,
]
QUEEN_TABLE = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20,
]
KING_MIDDLEGAME_TABLE = [   # hide the king behind its pawns
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20,
]
KING_ENDGAME_TABLE = [      # with queens gone, bring the king to the centre
    -50,-40,-30,-20,-20,-30,-40,-50,
    -30,-20,-10,  0,  0,-10,-20,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-30,  0,  0,  0,  0,-30,-30,
    -50,-30,-30,-30,-30,-30,-30,-50,
]

PIECE_SQUARE_TABLES = {
    chess.PAWN: PAWN_TABLE,
    chess.KNIGHT: KNIGHT_TABLE,
    chess.BISHOP: BISHOP_TABLE,
    chess.ROOK: ROOK_TABLE,
    chess.QUEEN: QUEEN_TABLE,
}

BISHOP_PAIR_BONUS = 30  # owning both bishops is worth a little extra

# ------------------------------------------------------------------------- GUI
WINDOW_SIZE = (900, 640)
MIN_WINDOW_SIZE = (780, 600)
FPS = 60
WINDOW_MARGIN = 16
MIN_PANEL_WIDTH = 250

LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)
SELECTED_HIGHLIGHT = (246, 246, 105, 170)      # RGBA colours are alpha-blended
LAST_MOVE_HIGHLIGHT = (205, 210, 106, 140)
CHECK_HIGHLIGHT = (220, 50, 50, 190)
LEGAL_MOVE_MARKER = (20, 20, 20, 75)

WHITE_PIECE_FILL = (250, 250, 245)
BLACK_PIECE_FILL = (52, 52, 56)
PIECE_OUTLINE = (20, 20, 20)
BLACK_PIECE_DETAIL = (235, 235, 235)

PANEL_BG = (38, 36, 33)
PANEL_TEXT = (236, 236, 236)
PANEL_MUTED = (160, 160, 156)
BUTTON_BG = (72, 70, 66)
BUTTON_HOVER = (98, 95, 89)
BUTTON_ACTIVE = (104, 158, 84)
BUTTON_DISABLED = (52, 51, 48)
STATUS_COLORS = {          # background colour of the status banner
    "info": (58, 56, 52),
    "check": (176, 120, 40),
    "win": (84, 140, 70),
    "draw": (96, 96, 120),
    "warn": (170, 70, 60),
}
CAPTURED_STRIP = (222, 205, 172)
PICKER_HOVER = (120, 160, 90)
