from collections import deque
from typing import Callable, Tuple, List, Optional
from .sudoku import SudokuBoard, PEERS, Coord
from .csp import SudokuCSP, Arc

EventHook = Callable[..., None]
NO_OP: EventHook = lambda *args, **kwargs: None


def _resolve_emit(tracer: Optional[object], emit: Optional[EventHook]) -> EventHook:
    if emit is not None:
        return emit
    if tracer is not None and hasattr(tracer, "emit"):
        return tracer.emit
    return NO_OP


def revise(csp: SudokuCSP, xi: Coord, xj: Coord, emit: EventHook = NO_OP) -> bool:
    emit("REVISE_CHECK", xi=xi, xj=xj)

    if len(csp.domains[xj]) != 1:
        return False

    fixed_val = next(iter(csp.domains[xj]))
    if fixed_val not in csp.domains[xi]:
        return False

    csp.domains[xi].remove(fixed_val)
    domain_after = sorted(csp.domains[xi])
    emit("PRUNE", xi=xi, xj=xj, val=fixed_val, domain_after=domain_after)

    # early conflict / singleton detection without waiting for the rest of the queue
    if len(domain_after) == 1:
        sole_val = domain_after[0]
        clash = next((xk for xk in PEERS[xi] if csp.domains[xk] == {sole_val}), None)
        if clash is not None:
            csp.domains[xi].clear()
            emit("WIPEOUT", xi=xi, xj=clash, val=sole_val)
        else:
            emit("SINGLETON", xi=xi, val=sole_val, domain_after=domain_after)

    return True


def ac3(
    csp: SudokuCSP,
    queue: Optional[List[Arc]] = None,
    tracer: Optional[object] = None,
    emit: Optional[EventHook] = None,
) -> bool:
    hook = _resolve_emit(tracer, emit)
    initial_arcs = queue if queue is not None else csp.arcs
    arc_queue = deque(initial_arcs)
    in_queue = set(initial_arcs)

    while arc_queue:
        xi, xj = arc_queue.popleft()
        in_queue.discard((xi, xj))

        changed = revise(csp, xi, xj, hook)
        added_arcs: List[Arc] = []

        if changed and len(csp.domains[xi]) > 0:
            for xk in PEERS[xi]:
                if xk != xj:
                    arc = (xk, xi)
                    if arc not in in_queue:
                        arc_queue.append(arc)
                        in_queue.add(arc)
                        added_arcs.append(arc)

        hook(
            "ARC_STEP",
            xi=xi,
            xj=xj,
            changed=changed,
            new_domain=sorted(csp.domains[xi]),
            added_arcs=added_arcs,
            queue_size=len(arc_queue),
        )

        if changed and len(csp.domains[xi]) == 0:
            return False

    return True


def solve_ac3(
    board: SudokuBoard,
    tracer: Optional[object] = None,
    emit: Optional[EventHook] = None,
) -> Tuple[bool, SudokuCSP, SudokuBoard]:
    hook = _resolve_emit(tracer, emit)
    csp = SudokuCSP(board)
    updated_board = board.clone()

    if not ac3(csp, emit=hook):
        return False, csp, updated_board

    for (r, c) in csp.variables:
        if len(csp.domains[(r, c)]) == 1 and updated_board.is_empty(r, c):
            val = next(iter(csp.domains[(r, c)]))
            updated_board.set(r, c, val)

    return csp.is_solved(), csp, updated_board