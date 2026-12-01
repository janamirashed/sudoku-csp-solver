import random
from .sudoku import SudokuBoard
from .csp import SudokuCSP
from .ac3 import solve_ac3
from .backtracking import solve_sudoku, backtracking


DIFFICULTY_CLUES = {
    "easy": 38,
    "intermediate": 30,
    "hard": 24,
}

MAX_ATTEMPTS = 20

def _random_solution() -> SudokuBoard:
    csp = SudokuCSP()  # blank csp, every cell {1..9}
    if not backtracking(csp, randomize=True):
        raise RuntimeError("failed to generate a full sudoku grid")  # should never happen
    return csp.to_board()


def generate_sudoku(difficulty: str = "easy") -> SudokuBoard:
    if difficulty not in DIFFICULTY_CLUES:
        raise ValueError(f"unknown difficulty '{difficulty}', choose from {list(DIFFICULTY_CLUES)}")

    target = DIFFICULTY_CLUES[difficulty]
    puzzle = None

    for _ in range(MAX_ATTEMPTS):
        puzzle = _random_solution()
        cells = [(r, c) for r in range(9) for c in range(9)]
        random.shuffle(cells)
        clues = 81

        for (r, c) in cells:
            if clues <= target:
                break
            old = puzzle.get(r, c)
            puzzle.set(r, c, 0)

            if difficulty == "easy" and not solve_ac3(puzzle.clone())[0]:
                puzzle.set(r, c, old)  # undo, this clue is needed
                continue
            clues -= 1

        if solve_sudoku(puzzle.clone())[0]:
            return puzzle

    return puzzle if puzzle is not None else _random_solution()