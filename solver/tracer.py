# execution tracer and search tree logger for arc consistency and backtracking
# records step-by-step domain prunings, arc revisions, and tree nodes for gui visualization and reports

from typing import List, Dict, Any, Optional, Tuple

Coord = Tuple[int, int]


class TraceStep:
    def __init__(
        self,
        step_id: int,
        step_type: str,  # 'INITIAL', 'AC3_REVISE', 'SINGLETON_ASSIGNED', 'SEARCH_ASSIGN', 'BACKTRACK'
        cell: Optional[Coord] = None,
        peer_cell: Optional[Coord] = None,
        value: Optional[int] = None,
        removed_values: Optional[List[int]] = None,
        domain_after: Optional[List[int]] = None,
        description: str = "",
        grid_snapshot: Optional[List[List[int]]] = None,
        domains_snapshot: Optional[Dict[str, List[int]]] = None,
    ):
        # discrete event logged during csp solving
        self.step_id = step_id
        self.step_type = step_type
        self.cell = cell
        self.peer_cell = peer_cell
        self.value = value
        self.removed_values = removed_values or []
        self.domain_after = domain_after or []
        self.description = description
        self.grid_snapshot = grid_snapshot
        self.domains_snapshot = domains_snapshot

    def to_dict(self) -> Dict[str, Any]:
        # serializes step to json-friendly dictionary
        return {
            "step_id": self.step_id,
            "step_type": self.step_type,
            "cell": list(self.cell) if self.cell else None,
            "peer_cell": list(self.peer_cell) if self.peer_cell else None,
            "value": self.value,
            "removed_values": self.removed_values,
            "domain_after": self.domain_after,
            "description": self.description,
            "grid_snapshot": self.grid_snapshot,
            "domains_snapshot": self.domains_snapshot,
        }


class TreeNode:
    def __init__(
        self,
        node_id: int,
        depth: int,
        cell: Optional[Coord] = None,
        value: Optional[int] = None,
        status: str = "exploring",  # 'exploring', 'success', 'pruned', 'backtrack'
        reason: str = "",
    ):
        # represents a decision node in the arc consistency / search tree for visualization
        self.node_id = node_id
        self.depth = depth
        self.cell = cell
        self.value = value
        self.status = status
        self.reason = reason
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
            "children": [c.to_dict() for c in self.children],
        }


class CSPTracer:
    def __init__(self, max_steps: int = 500):
        # caps maximum logged steps to keep frontend snappy
        self.max_steps = max_steps
        self.steps: List[TraceStep] = []
        self._step_counter = 0
        self._node_counter = 0

        # performance metric counters
        self.total_revisions = 0
        self.total_prunings = 0
        self.total_backtracks = 0
        self.total_assignments = 0

        # root of search / ac tree
        self.root_node = TreeNode(node_id=0, depth=0, status="root", reason="initial")
        self.current_tree_path: List[TreeNode] = [self.root_node]

    def record_step(self, step_type: str, **kwargs) -> None:
        # appends a step to trace history if under max_steps
        if len(self.steps) >= self.max_steps:
            return
        self._step_counter += 1
        step = TraceStep(step_id=self._step_counter, step_type=step_type, **kwargs)
        self.steps.append(step)

    def push_tree_node(self, cell: Coord, value: int, depth: int) -> TreeNode:
        # adds branch in search tree
        self._node_counter += 1
        node = TreeNode(
            node_id=self._node_counter,
            depth=depth,
            cell=cell,
            value=value,
            status="exploring",
        )
        self.current_tree_path[-1].add_child(node)
        self.current_tree_path.append(node)
        return node

    def pop_tree_node(self, status: str = "backtrack", reason: str = "") -> None:
        # marks node status and pops back up to parent
        if len(self.current_tree_path) > 1:  # never pop root_node
            node = self.current_tree_path.pop()
            node.status = status
            node.reason = reason

    def to_dict(self) -> Dict[str, Any]:
        # bundles metrics, step list, and tree for json response
        return {
            "total_steps": self._step_counter,
            "total_revisions": self.total_revisions,
            "total_prunings": self.total_prunings,
            "total_backtracks": self.total_backtracks,
            "total_assignments": self.total_assignments,
            "steps": [s.to_dict() for s in self.steps],
            "tree": self.root_node.to_dict(),
        }

    def print_summary(self) -> None:
        # prints ascii summary to console similar to 8-puzzle / connect-4
        print("\n" + "=" * 55)
        print(" SUDOKU CSP & ARC CONSISTENCY SUMMARY")
        print("=" * 55)
        print(f" Total Revisions:    {self.total_revisions}")
        print(f" Total Prunings:     {self.total_prunings}")
        print(f" Total Assignments:  {self.total_assignments}")
        print(f" Total Backtracks:   {self.total_backtracks}")
        print("=" * 55 + "\n")
