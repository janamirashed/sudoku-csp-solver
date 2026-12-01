# solver package: re-exports everything app.py imports
from .sudoku import SudokuBoard, PEERS
from .csp import SudokuCSP
from .tracer import CSPTracer
from .ac3 import ac3, revise, solve_ac3
from .backtracking import solve_sudoku, validate_puzzle, backtracking
from .generator import generate_sudoku

__all__ = [
    "SudokuBoard",
    "SudokuCSP",
    "CSPTracer",
    "ac3",
    "revise",
    "solve_ac3",
    "solve_sudoku",
    "validate_puzzle",
    "backtracking",
    "generate_sudoku",
]