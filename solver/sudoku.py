# sudoku board representation and helper utilities
# handles the 9x9 grid, coordinates, peer lookups, and basic validation

from typing import List, Tuple, Set, Dict, Optional, Union

# coordinate type: (row, col) with 0-indexed values 0..8
Coord = Tuple[int, int]


def get_peers(r: int, c: int) -> Set[Coord]:
    # returns all 20 peer coordinates for cell (r, c)
    # a peer is any distinct cell in the same row, same column, or same 3x3 box
    peers = set()

    # row peers (8 other cells in row r)
    for col in range(9):
        if col != c:
            peers.add((r, col))

    # column peers (8 other cells in column c)
    for row in range(9):
        if row != r:
            peers.add((row, c))

    # 3x3 subgrid box peers (remaining cells in the same 3x3 box)
    box_r, box_c = (r // 3) * 3, (c // 3) * 3
    for row in range(box_r, box_r + 3):
        for col in range(box_c, box_c + 3):
            if (row, col) != (r, c):
                peers.add((row, col))

    return peers


# precompute peers for all 81 cells once for fast lookup
PEERS: Dict[Coord, Set[Coord]] = {
    (r, c): get_peers(r, c)
    for r in range(9)
    for c in range(9)
}

# precompute row, column, and 3x3 box coordinate groups (units)
ROWS: List[List[Coord]] = [[(r, c) for c in range(9)] for r in range(9)]
COLS: List[List[Coord]] = [[(r, c) for r in range(9)] for c in range(9)]
BOXES: List[List[Coord]] = [
    [(br + r, bc + c) for r in range(3) for c in range(3)]
    for br in (0, 3, 6)
    for bc in (0, 3, 6)
]
ALL_UNITS: List[List[Coord]] = ROWS + COLS + BOXES


class SudokuBoard:
    def __init__(self, grid: Optional[Union[List[List[int]], str]] = None):
        # 9x9 board represented as a 2d array: grid[row][col]
        # 0 means the cell is empty; digits 1-9 represent fixed numbers
        self.grid: List[List[int]] = [[0] * 9 for _ in range(9)]
        if grid is not None:
            self.load(grid)

    def load(self, grid_input: Union[List[List[int]], str]) -> None:
        # loads board from either an 81-character string (digits / dots) or a 9x9 nested list
        if isinstance(grid_input, str):
            digits = [int(c) if c in "123456789" else 0 for c in grid_input if c in "0123456789."]
            if len(digits) != 81:
                raise ValueError("string representation must contain exactly 81 cells")
            for idx, val in enumerate(digits):
                self.grid[idx // 9][idx % 9] = val
        elif isinstance(grid_input, list):
            self.grid = [[int(cell) for cell in row] for row in grid_input]

    def get(self, r: int, c: int) -> int:
        # returns value at (r, c)
        return self.grid[r][c]

    def set(self, r: int, c: int, val: int) -> None:
        # sets value at (r, c)
        self.grid[r][c] = val

    def is_empty(self, r: int, c: int) -> bool:
        # checks if cell has no assigned number
        return self.grid[r][c] == 0

    def is_valid_move(self, r: int, c: int, val: int) -> bool:
        # checks if placing val at (r, c) violates any row, column, or 3x3 box rule
        # TODO: check peers to ensure val does not already appear in same row, col, or box
        pass

    def find_conflicts(self) -> List[Dict[str, any]]:
        # scans the board and returns any duplicate numbers within rows, cols, or 3x3 boxes
        # used for input validation and interactive bonus mode
        # TODO: iterate units and return list of conflict descriptors
        pass

    def is_complete(self) -> bool:
        # returns True if all 81 cells are non-zero and no constraints are violated
        # TODO: check completeness
        pass

    def to_grid(self) -> List[List[int]]:
        # returns a clean copy of the 9x9 list
        return [list(row) for row in self.grid]

    def to_string(self) -> str:
        # returns an 81-char string representation with '0' for empty cells
        return "".join(str(self.grid[r][c]) for r in range(9) for c in range(9))

    def clone(self) -> "SudokuBoard":
        # creates a deep copy of the board
        b = SudokuBoard()
        b.grid = [list(row) for row in self.grid]
        return b
