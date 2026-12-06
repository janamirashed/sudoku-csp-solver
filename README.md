<div align="center">

# Sudoku CSP Solver

*An interactive Sudoku solver powered by AC-3 arc consistency and MAC backtracking — featuring step-by-step constraint propagation playback, real-time SVG search tree visualization, puzzle generation, and live conflict checking served by Flask.*

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)

</div>

---

## Overview

Sudoku CSP Solver models Sudoku as a Constraint Satisfaction Problem (CSP) with 81 cell variables, `{1..9}` domains, and 1,620 directed binary inequality arcs. It applies **AC-3 (Arc Consistency)** with early singleton/wipeout detection for constraint propagation, and falls back to **MAC Backtracking** (MRV, Degree, and LCV heuristics) when propagation alone is not enough. The web interface visualizes every pruning and search decision through a step-by-step playback bar, an interactive SVG search tree, and live board highlighting, while logging every arc revision to `ac3_trace.log`.

---

## UI

<div align="center">
  <img src="assets/GUI_mode1.png" alt="Sudoku CSP Solver web interface" width="85%">
</div>

### Easy Puzzle

| Question | Answer |
|----------|--------|
| ![Easy puzzle](assets/easy_q.png) | ![Easy solution](assets/easy_a.png) |

### Hard Puzzle

| Question | Answer |
|----------|--------|
| ![Hard puzzle](assets/hard_q.png) | ![Hard solution](assets/hard_a.png) |

### AC-3 Execution Trace

<div align="center">
  <img src="assets/log_trace.png" alt="AC-3 execution trace log" width="85%">
</div>

---

## Features

- **Mode 1 (AI Agent):** Load the default board or generate an Easy, Intermediate, or Hard puzzle, then watch the solver step through AC-3 propagation and MAC backtracking
- **Mode 2 (User Input):** Enter a custom board, validate solvability before solving, and inspect any duplicate conflicts
- **Interactive Play:** Real-time constraint checking as you type digits, with peer crosshair shading, same-number highlighting, and red conflict markers
- **AC-3 + MAC Backtracking:** Combines arc consistency propagation with MRV, Degree, and LCV heuristics for fast solving on hard puzzles
- **Puzzle Generator:** Builds a random complete grid via backtracking and removes cells down to target clue counts (`38` / `30` / `24`), guaranteeing Easy puzzles are solvable by AC-3 alone
- **Dynamic Step-by-Step Playback:** Timeline slider, play/pause controls, speed selector, and narrative ticker walking through every pruning and assignment step
- **Interactive SVG Search Tree:** Visualizes branching decisions and backtracks during MAC search
- **Execution Log & Benchmarking:** Writes detailed arc revisions to `ac3_trace.log` and includes `benchmark.py` for evaluating runtime, revisions, prunings, and backtracks across difficulty tiers

---

## CSP Formulation

| Element | Definition |
|---------|------------|
| **Variables** | The 81 cells of the 9×9 grid |
| **Domains** | `{v}` for a given clue, `{1..9}` for an empty cell |
| **Constraints** | `Xi != Xj` for every pair of cells in the same row, column, or 3×3 box |
| **Arcs** | 81 cells × 20 peers = 1,620 directed arcs |

---

## Architecture

| Component | Technology | Role |
|-----------|------------|------|
| **Board Logic** | Python (`solver/sudoku.py`) | 9×9 grid representation, precomputed peers/units, move validation, and conflict scanning |
| **CSP Model** | Python (`solver/csp.py`) | 81 cell variables, domain initialization, consistency checks, and 1,620 directed arcs |
| **Arc Consistency** | Python (`solver/ac3.py`) | `revise()`, `ac3()` propagation queue with early singleton/wipeout detection, and `solve_ac3()` |
| **Search Engine** | Python (`solver/backtracking.py`) | MAC backtracking with MRV, Degree, LCV heuristics, and puzzle solvability validation |
| **Puzzle Generator** | Python (`solver/generator.py`) | Randomized backtracking generator for Easy, Intermediate, and Hard puzzles |
| **Execution Tracer** | Python (`solver/tracer.py`) | Step-by-step trace snapshots, search tree builder, and `ac3_trace.log` writer |
| **API Server** | Flask (`app.py`) | REST endpoints (`/api/generate`, `/api/validate`, `/api/solve`, `/api/check-cell`) |
| **Web GUI** | Vanilla JS + CSS (`static/`) | Interactive 9×9 board, highlighting, SVG search tree renderer, and playback controller |

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3, Flask |
| Algorithms | AC-3, MAC Backtracking, MRV / Degree / LCV Heuristics |
| Frontend | HTML5, Vanilla JavaScript, CSS3, Inline SVG |

---

## Performance Summary

| Difficulty | Clues | Avg Time (ms) | Avg Revisions | Avg Pruned | Avg Backtracks |
|------------|-------|---------------|---------------|------------|----------------|
| Easy | 38 | 5.34 | 2799.0 | 344.0 | 0.00 |
| Intermediate | 30 | 12.58 | 5764.2 | 509.6 | 10.00 |
| Hard | 24 | 13.82 | 5980.3 | 477.7 | 4.40 |

---

## Running Locally

**Prerequisites:** Python 3.10+

```bash
# create virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# run the web application
python app.py
```

App available at `http://127.0.0.1:5000`

### Running Benchmarks

```bash
# evaluate runtime, revisions, prunings, and backtracks across difficulties
python benchmark.py
```

---

## Authors

Jana Rashed · Esraa AbdElHay
