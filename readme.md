# Sudoku CSP Solver

Alexandria University, Faculty of Engineering, Computer and Systems Engineering Program
Artificial Intelligence Course (Fall 2026), Assignment 2, Part B

**Authors:** Esraa Abdelhay Mohamed, Jana Mohamed Rashed 

A Sudoku solver that models the game as a Constraint Satisfaction Problem (CSP). It uses **AC-3 (Arc Consistency)** for propagation and **MAC Backtracking** (MRV + Degree + LCV) when propagation alone is not enough. A web GUI shows the solving process step by step.

## Features

- **Mode 1 (AI Agent):** load the benchmark board or generate an Easy / Intermediate / Hard puzzle, then watch the agent solve it with a playback bar, reasoning trace, and search tree.
- **Mode 2 (User Input):** type your own board, validate that it is solvable, then let the agent solve it.
- **Interactive Play:** every digit you enter is checked immediately, and conflicting cells are highlighted in red.
- **Puzzle generator:** builds a random full grid with backtracking, then removes cells (38 / 30 / 24 clues). Easy puzzles are guaranteed to be solvable by AC-3 alone.
- **Execution log:** every arc revision is written to `ac3_trace.log`.

## CSP Formulation

| Element | Definition |
|---|---|
| Variables | The 81 cells of the grid |
| Domains | `{v}` for a given clue, `{1..9}` for an empty cell |
| Constraints | `Xi != Xj` for every pair of cells in the same row, column, or 3x3 box |
| Arcs | 81 cells x 20 peers = 1,620 directed arcs |

## Project Structure

```
sudoku-csp-solver/
├── app.py              # Flask REST API
├── assets/             # Screenshots and report
├── solver/
│   ├── sudoku.py       # Board, peers, units
│   ├── csp.py          # CSP model (variables, domains, arcs)
│   ├── ac3.py          # AC-3 with early singleton/wipeout detection
│   ├── backtracking.py # MAC backtracking, validation
│   ├── generator.py    # Random puzzle generator
│   └── tracer.py       # Event tracer, search tree, log writer
└── static/
    ├── index.html
    ├── game.js
    └── style.css
```

## How to Run

```bash
# 1. Create and activate a virtual environment (optional)
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / macOS

# 2. Install dependencies
pip install flask

# 3. Start the server
python app.py
```

Then open the address shown in the terminal (usually `http://127.0.0.1:5000`) in your browser.

## Screenshots

### GUI (Mode 1: AI Agent)

![GUI Mode 1](assets/GUI_mode1.png)

### Easy Puzzle

| Question | Answer |
|---|---|
| ![Easy question](assets/easy_q.png) | ![Easy answer](assets/easy_a.png) |

### Hard Puzzle

| Question | Answer |
|---|---|
| ![Hard question](assets/hard_q.png) | ![Hard answer](assets/hard_a.png) |

### AC-3 Execution Trace

![AC-3 log trace](assets/log_trace.png)

## Performance Summary

| Difficulty | Clues | Avg Time (ms) | Avg Revisions | Avg Pruned | Avg Backtracks |
|---|---|---|---|---|---|
| Easy | 38 | 5.34 | 2799.0 | 344.0 | 0.00 |
| Intermediate | 30 | 12.58 | 5764.2 | 509.6 | 10.00 |
| Hard | 24 | 13.82 | 5980.3 | 477.7 | 4.40 |

## Report

The full report is available at [assets/report.pdf](assets/report.pdf).