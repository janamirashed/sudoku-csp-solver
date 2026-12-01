import time
import statistics
from typing import List, Dict, Any
from solver import SudokuBoard, generate_sudoku, solve_sudoku, CSPTracer

# Default benchmark puzzle from Assignment 2 - Part B (Figure 1)
ASSIGNMENT_FIGURE_1 = [
    [7, 9, 0, 0, 1, 3, 6, 0, 0],
    [4, 0, 0, 0, 7, 0, 3, 0, 0],
    [1, 0, 0, 2, 4, 0, 9, 7, 5],
    [5, 0, 0, 6, 0, 0, 2, 0, 7],
    [0, 7, 0, 0, 0, 1, 8, 0, 0],
    [8, 0, 6, 9, 2, 0, 5, 0, 0],
    [6, 0, 1, 0, 0, 2, 0, 5, 3],
    [3, 0, 0, 0, 0, 0, 4, 0, 9],
    [0, 2, 4, 0, 3, 5, 0, 0, 0],
]


def evaluate_board(board: SudokuBoard) -> Dict[str, Any]:
    # 1. Pure timing run (without tracer overhead)
    start = time.perf_counter()
    solved, _ = solve_sudoku(board.clone())
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    # 2. Traced run to collect CSP search & AC-3 metrics (disable disk write)
    tracer = CSPTracer(max_steps=10000, log_filepath="")
    solve_sudoku(board.clone(), tracer)

    clues = sum(1 for r in range(9) for c in range(9) if board.get(r, c) != 0)
    return {
        "solved": solved,
        "clues": clues,
        "time_ms": elapsed_ms,
        "revisions": tracer.total_revisions,
        "prunings": tracer.total_prunings,
        "backtracks": tracer.total_backtracks,
    }


def run_benchmark(samples_per_difficulty: int = 10) -> None:
    print("=" * 84)
    print(" SUDOKU CSP SOLVER — PERFORMANCE BENCHMARK (AC-3 + MRV/Degree/LCV + MAC)")
    print("=" * 84)

    # Benchmark Assignment Figure 1 board first
    fig1_res = evaluate_board(SudokuBoard(ASSIGNMENT_FIGURE_1))
    print(
        f"\n[Assignment Figure 1] Clues: {fig1_res['clues']} | "
        f"Time: {fig1_res['time_ms']:.2f} ms | "
        f"Revisions: {fig1_res['revisions']} | "
        f"Prunings: {fig1_res['prunings']} | "
        f"Backtracks: {fig1_res['backtracks']}\n"
    )

    header = (
        f"{'Difficulty':<14} | {'Samples':<7} | {'Clues':<5} | "
        f"{'Avg Time (ms)':<13} | {'Min/Max (ms)':<15} | "
        f"{'Avg Revisions':<13} | {'Avg Pruned':<10} | {'Avg Backtracks':<14}"
    )
    print("-" * len(header))
    print(header)
    print("-" * len(header))

    summary_rows: List[Dict[str, Any]] = []

    for diff in ("easy", "intermediate", "hard"):
        results = []
        for _ in range(samples_per_difficulty):
            puzzle = generate_sudoku(diff)
            res = evaluate_board(puzzle)
            assert res["solved"], f"Generated {diff} puzzle was not solved!"
            results.append(res)

        times = [r["time_ms"] for r in results]
        avg_clues = statistics.mean(r["clues"] for r in results)
        avg_time = statistics.mean(times)
        min_time, max_time = min(times), max(times)
        avg_rev = statistics.mean(r["revisions"] for r in results)
        avg_prune = statistics.mean(r["prunings"] for r in results)
        avg_bt = statistics.mean(r["backtracks"] for r in results)

        summary_rows.append({
            "diff": diff.capitalize(),
            "clues": round(avg_clues, 1),
            "avg_time": avg_time,
            "min_time": min_time,
            "max_time": max_time,
            "avg_rev": avg_rev,
            "avg_prune": avg_prune,
            "avg_bt": avg_bt,
        })

        print(
            f"{diff.capitalize():<14} | {samples_per_difficulty:<7} | {avg_clues:<5.1f} | "
            f"{avg_time:<13.2f} | {min_time:>5.2f} - {max_time:<6.2f} | "
            f"{avg_rev:<13.1f} | {avg_prune:<10.1f} | {avg_bt:<14.2f}"
        )

    print("-" * len(header))



if __name__ == "__main__":
    run_benchmark(samples_per_difficulty=10)