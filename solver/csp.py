from typing import Dict, Set, List, Tuple, Optional
from .sudoku import SudokuBoard, PEERS, Coord

Arc = Tuple[Coord, Coord]

class SudokuCSP:
    def __init__(self, board: Optional[SudokuBoard] = None):
        self.variables: List[Coord] = [(r, c) for r in range(9) for c in range(9)]
        self.domains: Dict[Coord, Set[int]] = {}
        self.arcs: List[Arc] = []
        self._build_arcs()

        if board is not None:
            self.init_domains(board)
        else:
            self.reset_domains()

    def _build_arcs(self) -> None:
        self.arcs = []
        for xi in self.variables:
            for xj in PEERS[xi]:
                self.arcs.append((xi, xj))

    def reset_domains(self) -> None:
        self.domains = {cell: set(range(1, 10)) for cell in self.variables}

    def init_domains(self, board: SudokuBoard) -> None:
        # initial domain
        # - for each pre-filled cell: domain is restricted to {val}
        # - for each empty cell: domain is initialized to {1..9}
        self.domains = {}
        for (r, c) in self.variables:
            val = board.get(r, c)
            if val != 0:
                self.domains[(r, c)] = {val}
            else:
                self.domains[(r, c)] = set(range(1, 10))

    def is_solved(self) -> bool:
        return self.to_board().is_complete()

    def is_consistent(self) -> bool:
        return all(len(self.domains[var]) > 0 for var in self.variables)

    def to_board(self) -> SudokuBoard:
        board = SudokuBoard()
        for (r, c) in self.variables:
            if len(self.domains[(r, c)]) == 1:
                board.set(r, c, next(iter(self.domains[(r, c)])))
        return board

    def get_domains_dict(self) -> Dict[str, List[int]]:
        return {f"{r},{c}": sorted(list(self.domains[(r, c)])) for r in range(9) for c in range(9)}

    def clone(self) -> "SudokuCSP":
        # creates a deep copy of the csp and its variable domains for backtracking branching
        # shares immutable variables/arcs lists to avoid rebuilding 1620 arcs on every branch
        copy = SudokuCSP.__new__(SudokuCSP)
        copy.variables = self.variables
        copy.arcs = self.arcs
        copy.domains = {var: set(dom) for var, dom in self.domains.items()}
        return copy
