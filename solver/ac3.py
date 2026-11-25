# arc consistency (ac-3) algorithm for sudoku constraint propagation
# implements revise(xi, xj), ac3 arc queue loop, and singleton domain assignment

from collections import deque
from typing import Tuple, List, Optional
from .sudoku import SudokuBoard, PEERS, Coord
from .csp import SudokuCSP, Arc
from .tracer import CSPTracer


def revise(csp: SudokuCSP, xi: Coord, xj: Coord, tracer: Optional[CSPTracer] = None) -> bool:
    # enforces arc consistency on directed arc (Xi, Xj)
    # for each value x in Dom(Xi), check if there exists some y in Dom(Xj) such that x != y
    # in sudoku binary inequality:
    # if Dom(Xj) has only one value {v} and v == x, then x has no support in Xj, so remove x from Dom(Xi)
    # returns True if Dom(Xi) was modified, False otherwise
    #
    # TODO:
    # 1. check if xj has a singleton domain {fixed_val}
    # 2. if fixed_val is in Dom(xi), remove it and record in tracer
    # 3. return True if a value was removed
    pass


def ac3(csp: SudokuCSP, queue: Optional[List[Arc]] = None, tracer: Optional[CSPTracer] = None) -> bool:
    # standard ac-3 algorithm:
    # initializes queue with all arcs (or provided subset)
    # pops (Xi, Xj); if revise(Xi, Xj) removes a value:
    #   if Dom(Xi) is empty -> return False (domain wipeout / unsolvable)
    #   otherwise re-enqueue all arcs (Xk, Xi) for peers Xk of Xi (excluding Xj)
    # returns True if consistent, False if domain wipeout occurred
    #
    # TODO:
    # 1. initialize arc_queue with queue or csp.arcs
    # 2. while queue not empty: pop (xi, xj)
    # 3. if revise(csp, xi, xj): check wipeout, then add neighbors
    pass


def solve_ac3(board: SudokuBoard, tracer: Optional[CSPTracer] = None) -> Tuple[bool, SudokuCSP, SudokuBoard]:
    # applies initial domain reduction, runs ac-3, and updates grid based on reduced domains:
    # for each cell with singleton domain, assign that value to the cell (assignment requirement 2.3)
    # repeats the process until no more changes can be made
    #
    # returns (is_solved, csp, updated_board)
    #
    # TODO:
    # 1. initialize SudokuCSP from board
    # 2. iteratively apply ac3 and assign singletons until fixpoint
    # 3. return whether the board is completely solved
    pass
