# isolated event-driven execution tracer, search tree builder, and ac-3 log file generator
# listens to raw solver events via tracer.emit(...)

from typing import List, Dict, Any, Optional, Tuple

Coord = Tuple[int, int]


def _fmt_cell(rc: Coord) -> str:
    return f"R{rc[0] + 1}C{rc[1] + 1}"


class TraceStep:
    def __init__(
        self,
        step_id: int,
        step_type: str,
        cell: Optional[Coord] = None,
        peer_cell: Optional[Coord] = None,
        value: Optional[int] = None,
        removed_values: Optional[List[int]] = None,
        domain_after: Optional[List[int]] = None,
        description: str = "",
        domains_snapshot: Optional[Dict[str, List[int]]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.step_id = step_id
        self.step_type = step_type
        self.cell = cell
        self.peer_cell = peer_cell
        self.value = value
        self.removed_values = removed_values or []
        self.domain_after = domain_after or []
        self.description = description
        self.domains_snapshot = domains_snapshot
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "step_type": self.step_type,
            "cell": list(self.cell) if self.cell else None,
            "peer_cell": list(self.peer_cell) if self.peer_cell else None,
            "value": self.value,
            "removed_values": self.removed_values,
            "domain_after": self.domain_after,
            "description": self.description,
            "domains_snapshot": self.domains_snapshot,
            "metadata": self.metadata,
        }


class TreeNode:
    def __init__(
        self,
        node_id: int,
        depth: int,
        cell: Optional[Coord] = None,
        value: Optional[int] = None,
        status: str = "exploring",
        reason: str = "",
        step_index: Optional[int] = None,
    ):
        self.node_id = node_id
        self.depth = depth
        self.cell = cell
        self.value = value
        self.status = status
        self.reason = reason
        self.step_index = step_index
        self.children: List["TreeNode"] = []

    def add_child(self, child: "TreeNode") -> None:
        self.children.append(child)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "depth": self.depth,
            "cell": list(self.cell) if self.cell else None,
            "value": self.value,
            "status": self.status,
            "reason": self.reason,
            "step_index": self.step_index,
            "children": [c.to_dict() for c in self.children],
        }


class CSPTracer:
    def __init__(self, max_steps: int = 2500, log_filepath: str = "ac3_trace.log"):
        self.max_steps = max_steps
        self.log_filepath = log_filepath

        # frontend playback steps
        self.steps: List[TraceStep] = []
        self._step_counter = 0
        self._node_counter = 0

        # complete arc-by-arc text log (includes BOTH modified and unmodified arcs)
        self.log_lines: List[str] = []
        self._log_arc_counter = 0

        # performance metric counters
        self.total_revisions = 0
        self.total_prunings = 0
        self.total_backtracks = 0
        self.total_assignments = 0

        # search tree hierarchy state
        self.root_node = TreeNode(node_id=0, depth=0, status="root", reason="initial", step_index=0)
        self.current_tree_path: List[TreeNode] = [self.root_node]

    def _record(self, step_type: str, **kwargs) -> Optional[int]:
        if len(self.steps) >= self.max_steps:
            return None
        self._step_counter += 1
        self.steps.append(TraceStep(step_id=self._step_counter, step_type=step_type, **kwargs))
        return len(self.steps) - 1

    def record_step(self, step_type: str, **kwargs) -> Optional[int]:
        return self._record(step_type, **kwargs)

    def _push_node(self, cell: Coord, value: int, depth: int, step_index: Optional[int]) -> None:
        self._node_counter += 1
        node = TreeNode(
            node_id=self._node_counter,
            depth=depth,
            cell=cell,
            value=value,
            status="exploring",
            step_index=step_index,
        )
        self.current_tree_path[-1].add_child(node)
        self.current_tree_path.append(node)

    def _pop_node(self, status: str, reason: str = "") -> None:
        if len(self.current_tree_path) > 1:
            node = self.current_tree_path.pop()
            node.status = status
            node.reason = reason

    def emit(self, event: str, **data: Any) -> None:
        if event == "REVISE_CHECK":
            self.total_revisions += 1

        elif event == "ARC_STEP":
            self._log_arc_counter += 1
            xi, xj = _fmt_cell(data["xi"]), _fmt_cell(data["xj"])
            changed = data["changed"]
            dom_str = "{" + ", ".join(map(str, data["new_domain"])) + "}"
            added = data["added_arcs"]
            added_str = (
                ", ".join(f"({_fmt_cell(a[0])} -> {_fmt_cell(a[1])})" for a in added)
                if added else "None"
            )
            status = "MODIFIED" if changed else "NO CHANGE"

            self.log_lines.append(
                f"[{self._log_arc_counter:04d}] Arc ({xi} -> {xj}) | {status:<9} | "
                f"New Dom({xi}) = {dom_str:<27} | Added Arcs ({len(added)}): {added_str}"
            )

        elif event == "PRUNE":
            self.total_prunings += 1
            xi, xj, val = data["xi"], data["xj"], data["val"]
            self._record(
                "AC3_REVISE",
                cell=xi,
                peer_cell=xj,
                removed_values=[val],
                domain_after=data["domain_after"],
                description=f"pruned {val} from {xi} because peer {xj} is fixed to {val}",
            )

        elif event == "SINGLETON":
            self.total_assignments += 1
            xi, val = data["xi"], data["val"]
            self.log_lines.append(f"       -> Deduplication: {_fmt_cell(xi)} collapsed to singleton {{{val}}}")
            self._record(
                "SINGLETON_ASSIGNED",
                cell=xi,
                value=val,
                domain_after=data["domain_after"],
                description=f"assigned {val} to {xi} after domain reduced to singleton",
            )

        elif event == "WIPEOUT":
            xi, xj, val = data["xi"], data["xj"], data["val"]
            self.log_lines.append(f"       !! DOMAIN WIPEOUT at {_fmt_cell(xi)}: value {val} clashes with peer {_fmt_cell(xj)}")
            self._record(
                "DOMAIN_WIPEOUT",
                cell=xi,
                peer_cell=xj,
                domain_after=[],
                description=f"conflict at {xi}: only remaining value {val} clashes with peer {xj}",
            )

        elif event == "PHASE_AC3":
            csp = data["csp"]
            self.log_lines.append("=" * 80)
            self.log_lines.append(f"PHASE 1: INITIAL AC-3 (Empty cells: {data['empty_cells']}, Initial arcs: {data['total_arcs']})")
            self.log_lines.append("=" * 80)
            self._record(
                "PHASE_INITIAL_AC3",
                domains_snapshot=csp.get_domains_dict(),
                description="Phase 1: Run AC-3 over all 1,620 arcs before any search assignment",
                metadata={"empty_cells": data["empty_cells"], "total_arcs": data["total_arcs"]},
            )

        elif event == "PHASE_SEARCH":
            csp = data["csp"]
            self.log_lines.append("\n" + "=" * 80)
            self.log_lines.append(f"PHASE 2: MAC BACKTRACKING SEARCH ({data['remaining_cells']} undecided cells remaining)")
            self.log_lines.append("=" * 80)
            self._record(
                "PHASE_SEARCH_START",
                domains_snapshot=csp.get_domains_dict(),
                description=f"Initial AC-3 finished with {data['remaining_cells']} undecided cells. Starting MAC Search.",
                metadata={"remaining_cells": data["remaining_cells"]},
            )

        elif event == "SELECT_VAR":
            cell = data["cell"]
            best = data["candidates"][0]
            self.log_lines.append(
                f"\n[MRV+Degree] Selected {_fmt_cell(cell)} "
                f"(domain size={best['mrv']}, unassigned peers={best['degree']})"
            )
            self._record(
                "SELECT_VARIABLE",
                cell=cell,
                domain_after=data["domain_after"],
                description=f"MRV+Degree selected {cell} (size {best['mrv']}, degree {best['degree']})",
                metadata={
                    "depth": data["depth"],
                    "unassigned_count": data["unassigned_count"],
                    "candidates": data["candidates"],
                },
            )

        elif event == "ORDER_VALS":
            cell = data["cell"]
            scores_str = ", ".join(f"{s['value']}(eliminates {s['eliminations']})" for s in data["lcv_scores"])
            self.log_lines.append(f"[LCV]        Ordered values for {_fmt_cell(cell)}: {scores_str}")
            self._record(
                "ORDER_VALUES",
                cell=cell,
                domain_after=data["domain_after"],
                description=f"LCV ordered values for {cell}: {data['domain_after']}",
                metadata={"depth": data["depth"], "lcv_scores": data["lcv_scores"]},
            )

        elif event == "ASSIGN":
            self.total_assignments += 1
            csp, cell, val, depth = data["csp"], data["cell"], data["val"], data["depth"]
            self.log_lines.append(
                f">>> [Depth {depth}] ASSIGN {_fmt_cell(cell)} = {val} "
                f"(option {data['rank']}/{data['total_options']})"
            )
            step_idx = self._record(
                "SEARCH_ASSIGN",
                cell=cell,
                value=val,
                domain_after=[val],
                domains_snapshot=csp.get_domains_dict(),
                description=f"depth {depth}: assign {val} to {cell}",
                metadata={"depth": depth, "rank": data["rank"], "total_options": data["total_options"]},
            )
            self._push_node(cell, val, depth, step_idx)

        elif event == "MAC_START":
            cell, val, depth = data["cell"], data["val"], data["depth"]
            self.log_lines.append(f"    Running post-assignment AC-3 on 20 peer arcs of {_fmt_cell(cell)}...")
            self._record(
                "MAC_PROPAGATE",
                cell=cell,
                value=val,
                domain_after=[val],
                description=f"run AC-3 on 20 peer arcs pointing to {cell}={val}",
                metadata={"depth": depth},
            )

        elif event == "BRANCH_OK":
            self._pop_node("success", f"{data['val']} at {data['cell']} leads to a solution")

        elif event == "BACKTRACK":
            self.total_backtracks += 1
            csp, cell, val, depth, reason = data["csp"], data["cell"], data["val"], data["depth"], data["reason"]
            self.log_lines.append(f"<<< [Depth {depth}] BACKTRACK on {_fmt_cell(cell)} = {val} ({reason})")
            self._pop_node("backtrack", reason)
            self._record(
                "BACKTRACK",
                cell=cell,
                value=val,
                domain_after=sorted(csp.domains[cell]),
                domains_snapshot=csp.get_domains_dict(),
                description=f"backtrack: undo {val} at {cell} ({reason})",
                metadata={"depth": depth, "reason": reason},
            )

        elif event == "SOLVED":
            csp = data["csp"]
            msg = "Solved purely by initial AC-3!" if data.get("by_ac3_only") else "Solved via MAC Backtracking + AC-3!"
            self.log_lines.append("\n" + "=" * 80)
            self.log_lines.append(f"RESULT: {msg}")
            self.log_lines.append("=" * 80)
            self._record("SOLVED", domains_snapshot=csp.get_domains_dict(), description=msg)

    def get_log_text(self) -> str:
        header = [
            "SUDOKU CSP SOLVER — COMPLETE AC-3 & SEARCH EXECUTION LOG",
            f"Total Arc Revisions: {self.total_revisions} | Pruned Values: {self.total_prunings} | Backtracks: {self.total_backtracks}",
            "",
        ]
        text = "\n".join(header + self.log_lines)
        if self.log_filepath:
            try:
                with open(self.log_filepath, "w", encoding="utf-8") as f:
                    f.write(text)
            except OSError:
                pass
        return text

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_steps": self._step_counter,
            "total_revisions": self.total_revisions,
            "total_prunings": self.total_prunings,
            "total_backtracks": self.total_backtracks,
            "total_assignments": self.total_assignments,
            "steps": [s.to_dict() for s in self.steps],
            "tree": self.root_node.to_dict(),
            "log_text": self.get_log_text(),
        }

    def print_summary(self) -> None:
        print("\n" + "=" * 55)
        print(" SUDOKU CSP & ARC CONSISTENCY SUMMARY")
        print("=" * 55)
        print(f" Total Revisions:    {self.total_revisions}")
        print(f" Total Prunings:     {self.total_prunings}")
        print(f" Total Assignments:  {self.total_assignments}")
        print(f" Total Backtracks:   {self.total_backtracks}")
        print("=" * 55 + "\n")