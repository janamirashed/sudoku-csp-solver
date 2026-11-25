# flask web server and api endpoints for sudoku csp solver
# serves mode 1 (ai solver), mode 2 (user custom input), and bonus interactive play

import time
from flask import Flask, render_template, request, jsonify
from solver import (
    SudokuBoard,
    SudokuCSP,
    solve_ac3,
    solve_sudoku,
    validate_puzzle,
    generate_sudoku,
    CSPTracer,
)

app = Flask(__name__)


def error(message: str, status: int = 400):
    # helper to return json error responses with http status codes
    return jsonify({"success": False, "error": message}), status


@app.route("/")
def index():
    # serves the web gui to the browser
    return render_template("index.html")


@app.route("/api/generate", methods=["POST"])
def generate():
    # generates a random solvable sudoku board for a given difficulty
    # supported difficulties: 'easy', 'intermediate', 'hard'
    data = request.get_json() or {}
    difficulty = data.get("difficulty", "easy").lower()

    if difficulty not in ("easy", "intermediate", "hard"):
        return error("difficulty must be 'easy', 'intermediate', or 'hard'")

    try:
        # TODO: call generate_sudoku(difficulty) to produce board
        board = SudokuBoard()  # placeholder
        return jsonify({
            "success": True,
            "difficulty": difficulty,
            "board": board.to_grid(),
            "flat": board.to_string(),
        })
    except Exception as e:
        return error(str(e), 500)


@app.route("/api/validate", methods=["POST"])
def validate():
    # validates user-input board representation (assignment requirement 2.2)
    # checks row/col/box duplicates and ensures puzzle has a valid solution
    data = request.get_json() or {}
    grid_input = data.get("board")

    if not grid_input:
        return error("missing 'board' field in request")

    try:
        board = SudokuBoard(grid_input)
        # TODO: call validate_puzzle(board) to check solvability and conflicts
        is_valid, msg = True, "Board is valid and solvable."  # placeholder
        return jsonify({
            "success": True,
            "is_valid": is_valid,
            "message": msg,
            "conflicts": board.find_conflicts(),
        })
    except Exception as e:
        return error(f"Invalid board format: {str(e)}")


@app.route("/api/solve", methods=["POST"])
def solve():
    # main solving endpoint for mode 1 and mode 2
    # solves puzzle using ac-3 arc consistency, falls back to mac backtracking if needed
    # returns step trace, tree representation, and metrics for frontend visualization
    data = request.get_json() or {}
    grid_input = data.get("board")
    method = data.get("method", "ac3_mac")  # 'ac3_only' or 'ac3_mac'

    if not grid_input:
        return error("missing 'board' field in request")

    try:
        board = SudokuBoard(grid_input)
        tracer = CSPTracer()

        start_time = time.perf_counter()
        # TODO:
        # 1. run solve_ac3(board, tracer=tracer)
        # 2. if method == 'ac3_mac' and not fully solved, run solve_sudoku(board, tracer=tracer)
        # 3. bundle solution and tracer.to_dict() into response
        elapsed = time.perf_counter() - start_time

        return jsonify({
            "success": True,
            "method": method,
            "elapsed_ms": round(elapsed * 1000, 2),
            "solved": True,  # placeholder
            "initial_board": board.to_grid(),
            "solution_board": board.to_grid(),  # placeholder
            "trace": tracer.to_dict(),
        })
    except Exception as e:
        return error(f"Solving failed: {str(e)}", 500)


@app.route("/api/check-cell", methods=["POST"])
def check_cell():
    # bonus endpoint (assignment 3.2):
    # checks if a user-entered number at (row, col) is valid or violates constraints in real time
    data = request.get_json() or {}
    try:
        r = int(data.get("row"))
        c = int(data.get("col"))
        val = int(data.get("value"))
        grid_input = data.get("board")

        board = SudokuBoard(grid_input)
        # TODO: check if placing val at (r, c) violates constraints or keeps puzzle solvable
        is_valid = board.is_valid_move(r, c, val) if val != 0 else True
        return jsonify({
            "success": True,
            "row": r,
            "col": c,
            "value": val,
            "is_valid": is_valid,
        })
    except Exception as e:
        return error(str(e))


if __name__ == "__main__":
    # starts the development server on localhost:5000
    app.run(debug=True, port=5000)
