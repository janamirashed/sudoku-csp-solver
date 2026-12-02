from typing import List, Tuple, Dict, Optional, Union, Any

Coord = Tuple[int, int]

def get_peers(r: int, c: int) -> List[Coord]:
    peers: List[Coord] = []
    seen = {(r, c)}
    box_r, box_c = (r // 3) * 3, (c // 3) * 3

    for row in range(9):
        for col in range(9):
            coord = (row, col)
            if coord in seen:
                continue
            in_box = (box_r <= row < box_r + 3) and (box_c <= col < box_c + 3)
            if row == r or col == c or in_box:
                seen.add(coord)
                peers.append(coord)

    return peers


# precompute peers for all 81 cells once for fast lookup
PEERS: Dict[Coord, List[Coord]] = {
    (r, c): get_peers(r, c)
    for r in range(9)
    for c in range(9)
}

# precompute row, column, and 3x3 box coordinate groups (units: 9+9+9)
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
        return self.grid[r][c]

    def set(self, r: int, c: int, val: int) -> None:
        self.grid[r][c] = val

    def is_empty(self, r: int, c: int) -> bool:
        return self.grid[r][c] == 0

    def is_valid_move(self, r: int, c: int, val: int) -> bool:
        for (pr, pc) in PEERS[(r, c)]:
            if self.grid[pr][pc] == val:
                return False
        return True

    def find_conflicts(self) -> List[Dict[str, Any]]:
        conflicts = []
        for unit in ALL_UNITS:
            seen = {}  # maps digit -> first coord that placed it
            for (r, c) in unit:
                val = self.grid[r][c]
                if val == 0:
                    continue  # skip empty cells
                if val in seen:
                    # duplicate found: record both conflicting cells
                    conflicts.append({
                        "cell1": list(seen[val]),
                        "cell2": [r, c],
                        "val": val,
                    })
                else:
                    seen[val] = (r, c)
        return conflicts

    def is_complete(self) -> bool:
        # returns True if all 81 cells are filled and the board has no conflicts
        for r in range(9):
            for c in range(9):
                if self.grid[r][c] == 0:
                    return False  # still has empty cells
        return len(self.find_conflicts()) == 0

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
