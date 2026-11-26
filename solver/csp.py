# csp formulation for sudoku as defined in assignment section 2.3
# variables: 81 cells (row, col)
# domains: subsets of {1, 2, 3, 4, 5, 6, 7, 8, 9}
# constraints: binary inequality (Xi != Xj) between connected cells (in same row, column, box)
# arcs: directed pairs (Xi, Xj) for all peers; 81 * 20 = 1620 directed arcs

from typing import Dict, Set, List, Tuple, Optional
from .sudoku import SudokuBoard, PEERS, Coord

# an arc is a directed constraint edge from cell Xi to cell Xj
Arc = Tuple[Coord, Coord]


class SudokuCSP:
    def __init__(self, board: Optional[SudokuBoard] = None):
        # 81 variables representing each position in the 9x9 grid
        self.variables: List[Coord] = [(r, c) for r in range(9) for c in range(9)]

        # domain map: (r, c) -> set of possible remaining values
        # example: {(0, 0): {7}, (0, 2): {2, 5, 8}}
        self.domains: Dict[Coord, Set[int]] = {}

        # list of all 1,620 directed binary constraint arcs
        self.arcs: List[Arc] = []
        self._build_arcs()

        # initial domain setup:
        # - if a board is passed: pre-filled cells keep {val}, empty cells get {1..9}
        # - if board is None (blank csp): all 81 cells start with {1..9}, used for puzzle generation
        if board is not None:
            self.init_domains(board)
        else:
            self.reset_domains()

    def _build_arcs(self) -> None:
        # builds all directed arcs (Xi, Xj) for every variable and its 20 peers
        # 81 cells * 20 peers = 1620 total directed arcs
        # reverse arcs (Xj, Xi) are already included because we loop over all 81 cells (no extra * 2 needed)
        self.arcs = []
        for xi in self.variables:
            for xj in PEERS[xi]:
                self.arcs.append((xi, xj))

    def reset_domains(self) -> None:
        # sets domain of every variable to the full domain {1, 2, 3, 4, 5, 6, 7, 8, 9}
        self.domains = {cell: set(range(1, 10)) for cell in self.variables}

    def init_domains(self, board: SudokuBoard) -> None:
        # initial domain reduction (assignment requirement 2.3):
        # - for each pre-filled cell: domain is restricted to {val}
        # - for each empty cell: domain is initialized to {1..9}
        # example: if (0, 0) has 7 and (0, 2) is empty (0):
        #   self.domains[(0, 0)] = {7}
        #   self.domains[(0, 2)] = {1, 2, 3, 4, 5, 6, 7, 8, 9}
        self.domains = {}
        for (r, c) in self.variables:
            val = board.get(r, c)
            if val != 0:
                self.domains[(r, c)] = {val}
            else:
                self.domains[(r, c)] = set(range(1, 10))

    def is_solved(self) -> bool:
        # returns True if every variable has a singleton domain and no peer shares the same value
        for xi in self.variables:
            if len(self.domains[xi]) != 1:
                return False
            val = next(iter(self.domains[xi]))
            for xj in PEERS[xi]:
                if len(self.domains[xj]) == 1 and next(iter(self.domains[xj])) == val:
                    return False
        return True

    def is_consistent(self) -> bool:
        # returns True if no variable has suffered domain wipeout (domain size == 0)
        return all(len(self.domains[var]) > 0 for var in self.variables)

    def to_board(self) -> SudokuBoard:
        # converts current singleton domains into a SudokuBoard object
        # example:
        #   domains[(0, 0)] == {7} (size 1) -> board.set(0, 0, 7)
        #   domains[(0, 2)] == {2, 5, 8} (size > 1) -> stays 0 (empty)
        board = SudokuBoard()
        for (r, c) in self.variables:
            if len(self.domains[(r, c)]) == 1:
                board.set(r, c, next(iter(self.domains[(r, c)])))
        return board

    def get_domains_dict(self) -> Dict[str, List[int]]:
        # helper to export sorted domains for json serialization in api responses
        # example: (0, 2): {8, 2, 5} -> "0,2": [2, 5, 8]
        return {f"{r},{c}": sorted(list(self.domains[(r, c)])) for r in range(9) for c in range(9)}

    def clone(self) -> "SudokuCSP":
        # creates a deep copy of the csp and its variable domains for backtracking branching
        # shares immutable variables/arcs lists to avoid rebuilding 1620 arcs on every branch
        copy = SudokuCSP.__new__(SudokuCSP)
        copy.variables = self.variables
        copy.arcs = self.arcs
        copy.domains = {var: set(dom) for var, dom in self.domains.items()}
        return copy
