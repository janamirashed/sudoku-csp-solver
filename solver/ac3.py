# arc consistency (ac-3) algorithm for sudoku constraint propagation
# implements revise(xi, xj), ac3 arc queue loop, and singleton domain assignment

from collections import deque
from typing import Tuple, List, Optional
from .sudoku import SudokuBoard, PEERS, Coord
from .csp import SudokuCSP, Arc
from .tracer import CSPTracer


def revise(csp: SudokuCSP, xi: Coord, xj: Coord, tracer: Optional[CSPTracer] = None) -> bool:
    # enforces arc consistency on directed arc (Xi, Xj)
    # "support" means a valid partner value y in Dom(Xj) such that x != y
    # - if Dom(Xj) has 2+ values (e.g. {5, 7}), every x in Dom(Xi) has at least one partner y != x
    # - if Dom(Xj) has 1 value {v} (e.g. {7}) and v is in Dom(Xi) (e.g. {2, 7}), then v has no partner
    #   and is removed from Dom(Xi); if v is not in Dom(Xi), nothing changes
    # returns True if Dom(Xi) was modified (signaling ac3 to re-check Xi's peers), False otherwise
    if tracer is not None:
        tracer.total_revisions += 1

    if len(csp.domains[xj]) == 1:
        fixed_val = next(iter(csp.domains[xj]))  # grab the single value from xj's set
        if fixed_val in csp.domains[xi]:  # only prune if xi actually has this candidate
            csp.domains[xi].remove(fixed_val)  # delete unsupported value from xi's domain
            if tracer is not None:  # log step only if tracer was provided
                tracer.total_prunings += 1  # increment domains-pruned metric
                tracer.record_step(  # save snapshot for ui step playback
                    step_type="AC3_REVISE",
                    cell=xi,
                    peer_cell=xj,
                    removed_values=[fixed_val],
                    domain_after=sorted(csp.domains[xi]),  # sorted list for json serialization
                    description=f"pruned {fixed_val} from {xi} because peer {xj} is fixed to {fixed_val}",
                    grid_snapshot=csp.to_board().to_grid(),
                )
            return True
    return False


def ac3(csp: SudokuCSP, queue: Optional[List[Arc]] = None, tracer: Optional[CSPTracer] = None) -> bool:
    # standard ac-3 algorithm:
    # initializes queue with all arcs (or provided subset)
    # pops (Xi, Xj); if revise(Xi, Xj) removes a value:
    #   if Dom(Xi) is empty -> return False (domain wipeout / unsolvable)
    #   otherwise re-enqueue all arcs (Xk, Xi) for peers Xk of Xi (excluding Xj)
    # returns True if consistent, False if domain wipeout occurred
    arc_queue = deque(queue if queue is not None else csp.arcs)

    while arc_queue:
        xi, xj = arc_queue.popleft()
        if revise(csp, xi, xj, tracer):
            if len(csp.domains[xi]) == 0:
                return False  # domain wipeout: no valid value left for xi
            for xk in PEERS[xi]:
                if xk != xj:  # skip xj since we just revised against it (we don't revise the reverse pair)
                    arc_queue.append((xk, xi))  # xi goes second because xi changed and may now prune peer xk

    # queue emptied with no domain wipeout -> arc-consistent so far
    # note: True does not guarantee solved or 100% solvable (e.g. 3 cells all with {1, 2} pass pairwise checks);
    # solve_ac3 checks is_solved() and backtracking catches deeper multi-cell conflicts
    return True


def solve_ac3(board: SudokuBoard, tracer: Optional[CSPTracer] = None) -> Tuple[bool, SudokuCSP, SudokuBoard]:
    # applies initial domain reduction, runs ac-3, and updates grid based on reduced domains:
    # for each cell with singleton domain, assign that value to the cell (assignment requirement 2.3)
    # returns (is_solved, csp, updated_board)
    csp = SudokuCSP(board) # sets pre-filled clues to {val} and empty cells to {1..9}
    updated_board = board.clone() # clone to not touch og one

    # run ac-3 across all 1620 arcs; if False, a cell suffered domain wipeout (len == 0)
    # meaning the board is unsolvable, so stop early and return False
    if not ac3(csp, tracer=tracer):
        return False, csp, updated_board

    # assign all cells whose domains collapsed to a single value
    for (r, c) in csp.variables:
        if len(csp.domains[(r, c)]) == 1 and updated_board.is_empty(r, c):
            val = next(iter(csp.domains[(r, c)]))
            updated_board.set(r, c, val)
            if tracer is not None:
                tracer.total_assignments += 1
                tracer.record_step(
                    step_type="SINGLETON_ASSIGNED",
                    cell=(r, c),
                    value=val,
                    domain_after=[val],
                    description=f"assigned {val} to ({r}, {c}) after domain reduced to singleton",
                    grid_snapshot=updated_board.to_grid(),
                )

    return csp.is_solved(), csp, updated_board
