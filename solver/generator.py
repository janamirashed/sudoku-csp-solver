# random puzzle generator using backtracking search
# ensures generated puzzles are guaranteed to be solvable at chosen difficulty tiers
# (easy, intermediate, hard)

from typing import Tuple
from .sudoku import SudokuBoard
from .backtracking import solve_sudoku


# clue counts for different difficulty levels
DIFFICULTY_CLUES = {
    "easy": 38,          # ~36-40 clues, mostly solvable by ac-3 alone
    "intermediate": 30,  # ~28-32 clues, requires ac-3 + shallow search
    "hard": 24,          # ~22-26 clues, requires deeper backtracking search
}


def generate_sudoku(difficulty: str = "easy") -> SudokuBoard:
    # generates a random solvable sudoku puzzle for mode 1 and interactive play (assignment 2.2):
    # 1. generates a complete random valid solution using randomized backtracking
    # 2. removes cells randomly down to the target clue count while verifying solvability
    #
    # returns a valid, solvable SudokuBoard
    #
    # TODO: implement puzzle generation using backtracking
    pass
