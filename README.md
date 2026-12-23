# Chess vs Minimax AI

A fully playable chess game in Python where a human plays against an AI that chooses its moves with
our own **Minimax** implementation, plus **Alpha-Beta pruning**, move ordering, a transposition table
and iterative deepening. Built for the Artificial Intelligence course project (Adversarial Search),
Faculty of Computers and Artificial Intelligence.

![The game window](docs/images/02_selected_piece.png)

## Features

- Complete chess rules: all pieces, captures, check, checkmate, stalemate, castling (both sides),
  en passant, pawn promotion (with a piece picker) and draws (insufficient material, fifty-move rule,
  threefold repetition). An illegal move can never be played.
- Human vs AI, as White or Black (the board flips for Black).
- Difficulty = AI search depth (1 to 5: Beginner, Easy, Medium, Hard, Expert).
- Pygame interface: click a piece to see its legal moves, last-move and check highlighting, captured
  pieces and material balance, banners for check / checkmate / draw, New Game button, window resizing.
- The AI thinks in a background thread, so the window never freezes, and a search can be cancelled.
- The original Minimax and its optimizations are in **separate files**, and every optimization can be
  switched off, so their effect can be measured (`python benchmark.py`).

## Install and run

Python 3.10 or newer is recommended (developed and tested on Python 3.12).

```bash
# 1. get the code (clone the team repository, or unzip the project) and open a terminal in its folder
python -m venv .venv

# 2. activate the virtual environment
#    Windows (PowerShell):   .venv\Scripts\Activate.ps1
#    Windows (cmd):          .venv\Scripts\activate.bat
#    macOS / Linux:          source .venv/bin/activate

# 3. install the dependencies (chess, pygame, pytest)
pip install -r requirements.txt

# 4. play
python main.py
```

Options:

```bash
python main.py --depth 4      # AI search depth 1-5 (default 3)
python main.py --black        # play as Black (the AI opens)
python main.py --help
```

## How to play

1. Click one of your pieces: its legal moves are marked (a dot for a move, a ring for a capture).
2. Click a marked square to move. Clicking anywhere else shows "Illegal move" and plays nothing.
3. When a pawn reaches the last rank, choose the new piece in the dialog (Esc cancels).
4. The right-hand panel shows whose turn it is, the game status, the AI's last search (nodes and
   time), captured pieces, difficulty buttons 1-5, a button to switch sides and **New Game**.

## Project structure

```
chess_ai_project/
├── main.py                    entry point (command-line options)
├── benchmark.py               measures what each optimization buys
├── requirements.txt           chess, pygame, pytest
├── setup.cfg                  style (pycodestyle) and pytest settings
├── game/
│   ├── board.py               ChessBoard: validated moves, undo, game status (wraps python-chess)
│   ├── game_manager.py        GameManager: turns, players, captured pieces, status text
│   └── players.py             HumanPlayer, AIPlayer
├── ai/
│   ├── search.py              SearchAlgorithm base class (depth, node count, cancel, mate scoring)
│   ├── minimax.py             plain Minimax (the original algorithm)
│   ├── alpha_beta.py          Alpha-Beta + the optional optimizations
│   ├── evaluation.py          Evaluator: material + piece-square tables
│   ├── move_ordering.py       MoveOrderer (captures first, MVV-LVA)
│   └── transposition_table.py cache of searched positions
├── gui/
│   ├── chess_gui.py           window, event loop, click handling
│   ├── board_view.py          board, highlights, promotion picker
│   ├── panels.py              side panel and buttons
│   ├── piece_renderer.py      pieces drawn as vector shapes (no image files)
│   ├── layout.py              window geometry and click-to-square mapping
│   └── ai_worker.py           runs the AI search in a background thread
├── utils/constants.py         piece values, scores, depth limits, colours
├── tests/                     222 automated tests
└── docs/                      documentation, diagrams, screenshots
                               (make_diagrams.py / make_screenshots.py regenerate the images)
```

## Tests

```bash
python -m pytest            # about 20 seconds; runs without a screen
python -m pytest -q tests/test_ai.py
```

The 222 tests cover piece movement, illegal moves, check/checkmate/stalemate, castling, en passant,
promotion, draws, evaluation, Minimax move selection, equivalence of every optimized search with
plain Minimax, the GUI (driven by simulated mouse clicks), and complete games played start to finish.

## Documentation

| Document | Contents |
|---|---|
| [docs/project_documentation.md](docs/project_documentation.md) | Full project report (introduction to limitations) |
| [docs/algorithm_explanation.md](docs/algorithm_explanation.md) | Minimax, Alpha-Beta, evaluation, pseudocode, flowcharts, worked examples, complexity |
| [docs/discussion_questions.md](docs/discussion_questions.md) | Likely instructor questions with answers |
| [docs/team_and_git_guide.md](docs/team_and_git_guide.md) | Splitting the work, repository workflow, commit message suggestions |
| [docs/requirements_verification.md](docs/requirements_verification.md) | Each course requirement and the evidence that it is met |
| [docs/benchmark_results.txt](docs/benchmark_results.txt) | Measured speed of every configuration |

## Team

| Member | Module(s) |
|---|---|
| Ahmed Abdulrahman Mohammed | Module 1 |
| Ahmed Sayed Fahmey | Module 2 |
| Ahmed Samir Hassan | Module  3 |
| Noura Tarek Abbas | Module 4 |
| Ahmed Mohamed Saber | Module  5 |
| Ahmed Mohamed Ajaj | Module 6 |

## Credits

Chess rules: the [`chess`](https://pypi.org/project/chess/) library (python-chess). Window and drawing:
[pygame](https://www.pygame.org/). The search algorithms, evaluation function, game flow, interface and
piece drawings were written for this project.
