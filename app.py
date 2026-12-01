import time
from flask import Flask, request, jsonify, send_from_directory
from solver import (
    SudokuBoard,
    solve_sudoku,
    validate_puzzle,
    generate_sudoku,
    CSPTracer,
)

app = Flask(__name__)

# max trace steps sent to the browser (each step carries an 81-cell snapshot, so keep it bounded)
MAX_TRACE_STEPS = 2000


def error(message: str, status: int = 400):
    return jsonify({"success": False, "error": message}), status


def parse_board(grid_input) -> SudokuBoard:
    # builds a SudokuBoard from request json and checks it is a 9x9 grid of ints 0-9
    if (
        not isinstance(grid_input, list)
        or len(grid_input) != 9
        or any(not isinstance(row, list) or len(row) != 9 for row in grid_input)
    ):
        raise ValueError("board must be a 9x9 list")
    board = SudokuBoard(grid_input)
    for r in range(9):
        for c in range(9):
            if not 0 <= board.get(r, c) <= 9:
                raise ValueError(f"cell ({r + 1}, {c + 1}) must be 0-9")
    return board


@app.route("/")
def index():
    # serves the web gui to the browser
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/generate", methods=["POST"])
def generate():
    # generates a random solvable sudoku board for a given difficulty (backtracking-based generator)
    data = request.get_json() or {}
    difficulty = str(data.get("difficulty", "easy")).lower()

    if difficulty not in ("easy", "intermediate", "hard"):
        return error("difficulty must be 'easy', 'intermediate', or 'hard'")

    board = generate_sudoku(difficulty)
    return jsonify({
        "success": True,
        "difficulty": difficulty,
        "board": board.to_grid(),
    })


@app.route("/api/validate", methods=["POST"])
def validate():
    data = request.get_json() or {}
    if not data.get("board"):
        return error("missing 'board' field in request")

    try:
        board = parse_board(data["board"])
    except Exception as e:
        return error(f"Invalid board format: {e}")

    is_valid, message = validate_puzzle(board)
    return jsonify({
        "success": True,
        "is_valid": is_valid,
        "message": message,
        "conflicts": board.find_conflicts(),
    })


@app.route("/api/solve", methods=["POST"])
def solve():
    data = request.get_json() or {}
    if not data.get("board"):
        return error("missing 'board' field in request")

    try:
        board = parse_board(data["board"])
    except Exception as e:
        return error(f"Invalid board format: {e}")

    if board.find_conflicts():
        return jsonify({"success": False, "error": "Board has duplicate numbers; fix the conflicts first."})

    try:
        # timing run without tracer so logging overhead doesn't distort the difficulty comparison
        start = time.perf_counter()
        ok, _ = solve_sudoku(board.clone())
        elapsed_ms = (time.perf_counter() - start) * 1000
        if not ok:
            return jsonify({"success": False, "error": "This board has no valid solution."})

        # traced run for playback + .log file generation
        tracer = CSPTracer(max_steps=MAX_TRACE_STEPS)
        solved, sol_board = solve_sudoku(board.clone(), tracer)
        if not solved or sol_board is None:
            return jsonify({"success": False, "error": "This board has no valid solution."})

        solution = sol_board.to_grid()
        trace = tracer.to_dict()

        return jsonify({
            "success": True,
            "elapsed_ms": round(elapsed_ms, 2),
            "solution_board": solution,
            "trace": trace,
        })
    except Exception as e:
        return error(f"Solving failed: {e}", 500)


@app.route("/api/check-cell", methods=["POST"])
def check_cell():
    data = request.get_json() or {}
    try:
        r = int(data.get("row"))
        c = int(data.get("col"))
        val = int(data.get("value"))
        if not (0 <= r < 9 and 0 <= c < 9 and 0 <= val <= 9):
            return error("row/col must be 0-8 and value 0-9")

        # is_valid_move only looks at peers, so the value already sitting in (r, c) doesn't matter
        is_valid = True
        if val != 0:
            board = parse_board(data.get("board"))
            is_valid = board.is_valid_move(r, c, val)

        return jsonify({"success": True, "row": r, "col": c, "value": val, "is_valid": is_valid})
    except Exception as e:
        return error(str(e))


if __name__ == "__main__":
    app.run(debug=True, port=5000)