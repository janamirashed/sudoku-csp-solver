import random
from typing import Optional, Tuple, List, Dict, Any
from .sudoku import SudokuBoard, PEERS, Coord
from .csp import SudokuCSP
from .ac3 import ac3, EventHook, NO_OP, _resolve_emit

def select_unassigned_variable(
    csp: SudokuCSP,
    emit: EventHook = NO_OP,
    depth: int = 0,
) -> Optional[Coord]:
    # chooses unassigned cell using minimum remaining values (mrv) + degree tie-breaker
    candidates: List[Dict[str, Any]] = []

    for cell in csp.variables:
        size = len(csp.domains[cell])
        if size <= 1:
            continue
        degree = sum(1 for p in PEERS[cell] if len(csp.domains[p]) > 1)
        candidates.append({
            "cell": list(cell),
            "domain": sorted(csp.domains[cell]),
            "mrv": size,
            "degree": degree,
            "_key": (size, -degree, cell),
        })

    if not candidates:
        return None

    candidates.sort(key=lambda item: item["_key"])
    best = candidates[0]
    best_cell: Coord = (best["cell"][0], best["cell"][1])

    emit(
        "SELECT_VAR",
        cell=best_cell,
        domain_after=best["domain"],
        depth=depth + 1,
        unassigned_count=len(candidates),
        candidates=[{k: v for k, v in c.items() if k != "_key"} for c in candidates[:5]],
    )
    return best_cell


def order_domain_values(
    csp: SudokuCSP,
    var: Coord,
    randomize: bool = False,
    emit: EventHook = NO_OP,
    depth: int = 0,
) -> List[int]:
    # orders Dom(var) by least-constraining-value (lcv)
    values = sorted(csp.domains[var])
    if randomize:
        random.shuffle(values)
        return values

    scored: List[Dict[str, Any]] = []
    for v in values:
        affected_peers = [
            list(p) for p in sorted(PEERS[var])
            if len(csp.domains[p]) > 1 and v in csp.domains[p]
        ]
        scored.append({
            "value": v,
            "eliminations": len(affected_peers),
            "affected_peers": affected_peers,
        })

    scored.sort(key=lambda item: (item["eliminations"], item["value"]))
    ordered = [item["value"] for item in scored]

    emit(
        "ORDER_VALS",
        cell=var,
        domain_after=ordered,
        depth=depth + 1,
        lcv_scores=scored,
    )
    return ordered


def backtracking(
    csp: SudokuCSP,
    tracer: Optional[object] = None,
    randomize: bool = False,
    depth: int = 0,
    emit: Optional[EventHook] = None,
) -> bool:
    hook = _resolve_emit(tracer, emit)
    var = select_unassigned_variable(csp, emit=hook, depth=depth)
    if var is None:
        return csp.is_solved()

    ordered_vals = order_domain_values(csp, var, randomize=randomize, emit=hook, depth=depth)

    for rank, val in enumerate(ordered_vals):
        saved = {cell: set(dom) for cell, dom in csp.domains.items()}

        csp.domains[var] = {val}
        hook(
            "ASSIGN",
            csp=csp,
            cell=var,
            val=val,
            depth=depth + 1,
            rank=rank + 1,
            total_options=len(ordered_vals),
        )
        hook("MAC_START", cell=var, val=val, depth=depth + 1)

        queue = [(xk, var) for xk in PEERS[var]]
        consistent = ac3(csp, queue, emit=hook)

        if consistent and backtracking(csp, randomize=randomize, depth=depth + 1, emit=hook):
            hook("BRANCH_OK", cell=var, val=val)
            return True

        csp.domains = saved
        reason = "domain wipeout after AC-3" if not consistent else "subtree has no valid solution"
        hook("BACKTRACK", csp=csp, cell=var, val=val, depth=depth + 1, reason=reason)

    return False


def solve_sudoku(
    board: SudokuBoard,
    tracer: Optional[object] = None,
    emit: Optional[EventHook] = None,
) -> Tuple[bool, Optional[SudokuBoard]]:
    if board.find_conflicts():
        return False, None

    hook = _resolve_emit(tracer, emit)
    csp = SudokuCSP(board)

    empty_cells = sum(1 for v in csp.variables if len(csp.domains[v]) > 1)
    hook("PHASE_AC3", csp=csp, empty_cells=empty_cells, total_arcs=len(csp.arcs))

    if not ac3(csp, emit=hook):
        return False, None

    if csp.is_solved():
        hook("SOLVED", csp=csp, by_ac3_only=True)
        return True, csp.to_board()

    remaining = sum(1 for v in csp.variables if len(csp.domains[v]) > 1)
    hook("PHASE_SEARCH", csp=csp, remaining_cells=remaining)

    if backtracking(csp, emit=hook):
        hook("SOLVED", csp=csp, by_ac3_only=False)
        return True, csp.to_board()

    return False, None


def validate_puzzle(board: SudokuBoard) -> Tuple[bool, str]:
    for r in range(9):
        for c in range(9):
            if not 0 <= board.get(r, c) <= 9:
                return False, f"invalid value {board.get(r, c)} at ({r}, {c}); use 0-9 (0 = empty)"

    conflicts = board.find_conflicts()
    if conflicts:
        first = conflicts[0]
        return False, (f"{len(conflicts)} conflict(s) found, e.g. {first['val']} repeated at "
                       f"{tuple(first['cell1'])} and {tuple(first['cell2'])}")

    solved, _ = solve_sudoku(board.clone())
    if not solved:
        return False, "no conflicts, but the puzzle has no solution"
    return True, "puzzle is valid and solvable"