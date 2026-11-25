// game.js — sudoku csp controller with arc consistency, same-number highlighting, and real-time conflict checking

const ROWS = 9;
const COLS = 9;

// default puzzle from assignment 2 - part b pdf figure 1
const DEFAULT_PUZZLE = [
  [7, 9, 0, 0, 1, 3, 6, 0, 0],
  [4, 0, 0, 0, 7, 0, 3, 0, 0],
  [1, 0, 0, 2, 4, 0, 9, 7, 5],
  [5, 0, 0, 6, 0, 0, 2, 0, 7],
  [0, 7, 0, 0, 0, 1, 8, 0, 0],
  [8, 0, 6, 9, 2, 0, 5, 0, 0],
  [6, 0, 1, 0, 0, 2, 0, 5, 3],
  [3, 0, 0, 0, 0, 0, 4, 0, 9],
  [0, 2, 4, 0, 3, 5, 0, 0, 0],
];

// board state
let grid = DEFAULT_PUZZLE.map((row) => [...row]);
let initialGrid = DEFAULT_PUZZLE.map((row) => [...row]);
let selectedCell = null;
let currentMode = "mode1"; // 'mode1', 'mode2', 'interactive'

// dom elements
const boardEl = document.getElementById("sudoku-board");
const statusLabel = document.getElementById("status-label");
const statusSub = document.getElementById("status-sub");

// metrics elements
const statTime = document.getElementById("stat-time");
const statRevisions = document.getElementById("stat-revisions");
const statPrunings = document.getElementById("stat-prunings");
const statBacktracks = document.getElementById("stat-backtracks");

// control buttons & selectors
const modeSelect = document.getElementById("mode-select");
const diffSelect = document.getElementById("diff-select");
const btnGenerate = document.getElementById("btn-generate");
const btnSolve = document.getElementById("btn-solve");
const btnValidate = document.getElementById("btn-validate");
const btnClear = document.getElementById("btn-clear");

// playback & tree elements
const btnStepFirst = document.getElementById("btn-step-first");
const btnStepPrev = document.getElementById("btn-step-prev");
const btnStepPlay = document.getElementById("btn-step-play");
const btnStepNext = document.getElementById("btn-step-next");
const btnStepLast = document.getElementById("btn-step-last");
const stepSlider = document.getElementById("step-slider");
const stepCounter = document.getElementById("step-counter");
const speedSelect = document.getElementById("speed-select");
const stepNarrative = document.getElementById("step-narrative");
const treeSvg = document.getElementById("tree-svg");

// playback state
let playbackSteps = [];
let currentStepIndex = 0;
let isPlaying = false;
let playInterval = null;


// helper to post json to flask backend
async function postAPI(endpoint, data = {}) {
  try {
    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    return await res.json();
  } catch (err) {
    console.error("API error:", err);
    return { success: false, error: err.message };
  }
}


// checks if any duplicate numbers exist in rows, cols, or 3x3 boxes
function findConflicts(boardData) {
  const conflicts = [];

  // check rows
  for (let r = 0; r < ROWS; r++) {
    const seen = {};
    for (let c = 0; c < COLS; c++) {
      const val = boardData[r][c];
      if (val !== 0) {
        if (seen[val] !== undefined) {
          conflicts.push({ cell1: [r, seen[val]], cell2: [r, c], val });
        } else {
          seen[val] = c;
        }
      }
    }
  }

  // check columns
  for (let c = 0; c < COLS; c++) {
    const seen = {};
    for (let r = 0; r < ROWS; r++) {
      const val = boardData[r][c];
      if (val !== 0) {
        if (seen[val] !== undefined) {
          conflicts.push({ cell1: [seen[val], c], cell2: [r, c], val });
        } else {
          seen[val] = r;
        }
      }
    }
  }

  // check 3x3 boxes
  for (let br = 0; br < 9; br += 3) {
    for (let bc = 0; bc < 9; bc += 3) {
      const seen = {};
      for (let r = 0; r < 3; r++) {
        for (let c = 0; c < 3; c++) {
          const row = br + r;
          const col = bc + c;
          const val = boardData[row][col];
          if (val !== 0) {
            if (seen[val] !== undefined) {
              conflicts.push({ cell1: seen[val], cell2: [row, col], val });
            } else {
              seen[val] = [row, col];
            }
          }
        }
      }
    }
  }

  return conflicts;
}


// builds the 9x9 grid in the dom
function initBoard() {
  boardEl.innerHTML = "";

  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const cell = document.createElement("div");
      cell.className = "sudoku-cell";
      cell.dataset.row = r;
      cell.dataset.col = c;

      // add horizontal separator line below 3rd and 6th rows
      if (r === 2 || r === 5) {
        cell.classList.add("cell-border-bottom");
      }

      cell.addEventListener("click", () => selectCell(r, c));
      boardEl.appendChild(cell);
    }
  }

  // global keyboard listener for cell editing
  document.addEventListener("keydown", handleKeyDown);
}


// updates cell values, same-number highlights, peer crosshair, and conflict highlights
function renderBoard(boardData = grid, highlightCell = null) {
  const activeConflicts = findConflicts(boardData);
  const conflictSet = new Set(
    activeConflicts.flatMap((cf) => [
      `${cf.cell1[0]},${cf.cell1[1]}`,
      `${cf.cell2[0]},${cf.cell2[1]}`,
    ])
  );

  // update status subtext if conflicts exist
  if (activeConflicts.length > 0) {
    statusSub.textContent = `Conflict: Duplicate ${activeConflicts[0].val}!`;
    statusSub.classList.add("error");
  } else {
    statusSub.classList.remove("error");
  }

  // value of currently selected cell (if non-zero) to highlight all identical numbers across the board
  const selectedVal = (selectedCell && boardData[selectedCell.row][selectedCell.col]) || 0;

  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const cell = boardEl.children[r * COLS + c];
      const val = boardData[r][c];

      cell.textContent = val !== 0 ? val : "";
      cell.className = "sudoku-cell";

      if (r === 2 || r === 5) {
        cell.classList.add("cell-border-bottom");
      }

      // pre-filled clue vs user / ai entered number
      if (initialGrid[r][c] !== 0) {
        cell.classList.add("prefilled");
      } else if (val !== 0) {
        cell.classList.add("solved-ai");
      }

      // peer crosshair: only highlight row/col/box of the selected cell
      if (selectedCell) {
        const sameRow = selectedCell.row === r;
        const sameCol = selectedCell.col === c;
        const sameBox =
          Math.floor(selectedCell.row / 3) === Math.floor(r / 3) &&
          Math.floor(selectedCell.col / 3) === Math.floor(c / 3);
        if (sameRow || sameCol || sameBox) cell.classList.add("peer-highlight");
      }

      // same-number highlight: highlights wherever all identical digits are placed
      if (selectedVal !== 0 && val === selectedVal) {
        cell.classList.add("same-number");
      }

      // active selected cell
      if (selectedCell && selectedCell.row === r && selectedCell.col === c) {
        cell.classList.add("selected");
      }

      // AC-3 revision animation highlight
      if (highlightCell && highlightCell[0] === r && highlightCell[1] === c) {
        cell.classList.add("highlight-revised");
      }

      // red conflict highlight for invalid duplicates
      if (conflictSet.has(`${r},${c}`)) {
        cell.classList.add("conflict");
      }
    }
  }
}


// selects a cell for user input and highlights all identical numbers + peers
function selectCell(r, c) {
  selectedCell = { row: r, col: c };
  renderBoard();
}


// handles digit input (1-9) or clearing (0, backspace, delete)
async function handleKeyDown(e) {
  if (!selectedCell) return;
  const { row, col } = selectedCell;

  // in Mode 1, direct editing is disabled to preserve AI demonstration
  if (currentMode === "mode1") return;

  if (e.key >= "1" && e.key <= "9") {
    const val = parseInt(e.key, 10);
    grid[row][col] = val;

    renderBoard();

    // in interactive mode: check backend validity
    if (currentMode === "interactive") {
      const res = await postAPI("/api/check-cell", { row, col, value: val, board: grid });
      if (res && res.is_valid === false) {
        statusSub.textContent = `Constraint violated at (${row + 1}, ${col + 1})!`;
        statusSub.classList.add("error");
      } else {
        statusSub.textContent = `Valid move at (${row + 1}, ${col + 1})`;
        statusSub.classList.remove("error");
      }
    }
  } else if (e.key === "Backspace" || e.key === "Delete" || e.key === "0") {
    grid[row][col] = 0;
    renderBoard();
  }
}


// generates a new puzzle based on selected difficulty
async function generatePuzzle() {
  stopPlayback();
  const diff = diffSelect.value;
  statusSub.textContent = `Generating ${diff} puzzle...`;
  statusSub.classList.remove("error");

  const res = await postAPI("/api/generate", { difficulty: diff });
  if (res.success && res.board) {
    grid = res.board.map((row) => [...row]);
    initialGrid = res.board.map((row) => [...row]);
    selectedCell = null;
    resetMetrics();
    renderBoard();
    statusSub.textContent = `${diff.toUpperCase()} puzzle ready`;
    stepNarrative.textContent = `Generated ${diff} puzzle with guaranteed solvability.`;
  }
}


// validates current board state and solvability
async function validatePuzzle() {
  statusSub.textContent = "Validating board...";
  statusSub.classList.remove("error");

  const res = await postAPI("/api/validate", { board: grid });
  if (res.success) {
    if (res.is_valid) {
      statusSub.textContent = "Board is valid & solvable!";
      statusSub.classList.remove("error");
      stepNarrative.textContent = "Validation passed: No duplicate constraints and puzzle is solvable.";
      renderBoard(grid);
    } else {
      statusSub.textContent = "Board is invalid!";
      statusSub.classList.add("error");
      stepNarrative.textContent = `Validation failed: ${res.message}`;
      renderBoard(grid);
    }
  }
}


// solves the puzzle and prepares the step-by-step playback
async function solvePuzzle() {
  stopPlayback();
  statusSub.textContent = "Solving CSP...";
  statusSub.classList.remove("error");

  const res = await postAPI("/api/solve", { board: grid });
  if (res.success) {
    statTime.textContent = `${res.elapsed_ms || 0} ms`;
    statRevisions.textContent = res.trace ? res.trace.total_revisions : 0;
    statPrunings.textContent = res.trace ? res.trace.total_prunings : 0;
    statBacktracks.textContent = res.trace ? res.trace.total_backtracks : 0;

    if (res.trace && res.trace.steps && res.trace.steps.length > 0) {
      playbackSteps = res.trace.steps;
      stepSlider.max = playbackSteps.length - 1;
      stepSlider.value = 0;
      goToStep(0);
      drawTree(res.trace.tree);
      statusSub.textContent = "Solved! Use playback bar to step.";
    } else if (res.solution_board) {
      grid = res.solution_board;
      renderBoard();
      statusSub.textContent = "Solved!";
    }
  } else {
    statusSub.textContent = "Solving failed";
    statusSub.classList.add("error");
    stepNarrative.textContent = res.error || "No solution found.";
  }
}


// resets metrics chips to default dashes
function resetMetrics() {
  statTime.textContent = "—";
  statRevisions.textContent = "—";
  statPrunings.textContent = "—";
  statBacktracks.textContent = "—";
  playbackSteps = [];
  stepSlider.max = 0;
  stepSlider.value = 0;
  stepCounter.textContent = "Step 0 / 0";
}


// navigates to a specific step in the solving trace
function goToStep(index) {
  if (index < 0 || index >= playbackSteps.length) return;
  currentStepIndex = index;
  stepSlider.value = index;
  stepCounter.textContent = `Step ${index + 1} / ${playbackSteps.length}`;

  const step = playbackSteps[index];
  stepNarrative.textContent = step.description || `Step ${step.step_id}: ${step.step_type}`;

  if (step.grid_snapshot) {
    renderBoard(step.grid_snapshot, step.cell);
  } else {
    renderBoard(grid, step.cell);
  }
}


// playback controller functions
function stepNext() {
  if (currentStepIndex < playbackSteps.length - 1) {
    goToStep(currentStepIndex + 1);
  } else {
    stopPlayback();
  }
}

function stepPrev() {
  if (currentStepIndex > 0) {
    goToStep(currentStepIndex - 1);
  }
}

function togglePlay() {
  if (isPlaying) {
    stopPlayback();
  } else {
    startPlayback();
  }
}

function startPlayback() {
  if (playbackSteps.length === 0) return;
  isPlaying = true;
  btnStepPlay.textContent = "⏸ PAUSE";
  const interval = parseInt(speedSelect.value, 10) || 400;
  playInterval = setInterval(() => {
    if (currentStepIndex >= playbackSteps.length - 1) {
      stopPlayback();
    } else {
      stepNext();
    }
  }, interval);
}

function stopPlayback() {
  isPlaying = false;
  btnStepPlay.textContent = "▶ PLAY";
  if (playInterval) {
    clearInterval(playInterval);
    playInterval = null;
  }
}


// renders svg tree visualizer for search tree (matching connect-4 tree)
function drawTree(rootNode) {
  if (!rootNode) return;
  treeSvg.innerHTML = "";

  const nodeRadius = 14;
  let nextX = 40;

  function traverse(node, depth, parentX, parentY) {
    const x = nextX;
    const y = 30 + depth * 55;
    nextX += 45;

    // draw branch from parent
    if (parentX !== undefined) {
      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", parentX);
      line.setAttribute("y1", parentY);
      line.setAttribute("x2", x);
      line.setAttribute("y2", y);
      line.setAttribute("stroke", "#000");
      line.setAttribute("stroke-width", "2");
      treeSvg.appendChild(line);
    }

    // draw circle node
    const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    circle.setAttribute("cx", x);
    circle.setAttribute("cy", y);
    circle.setAttribute("r", nodeRadius);
    circle.setAttribute("fill", node.status === "backtrack" ? "#fd6687" : "#ede9fe");
    circle.setAttribute("stroke", "#000");
    circle.setAttribute("stroke-width", "2.5");
    treeSvg.appendChild(circle);

    // node label text
    const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
    text.setAttribute("x", x);
    text.setAttribute("y", y + 4);
    text.setAttribute("text-anchor", "middle");
    text.setAttribute("font-size", "10px");
    text.setAttribute("font-weight", "bold");
    text.setAttribute("fill", "#000");
    text.textContent = node.value || (node.depth === 0 ? "R" : "");
    treeSvg.appendChild(text);

    if (node.children) {
      for (const child of node.children) {
        traverse(child, depth + 1, x, y);
      }
    }
  }

  traverse(rootNode, 0);
  treeSvg.setAttribute("width", Math.max(nextX + 40, 800));
}


// mode switching handler
modeSelect.addEventListener("change", (e) => {
  currentMode = e.target.value;
  stopPlayback();

  if (currentMode === "mode1") {
    statusLabel.textContent = "MODE 1: AI AGENT";
    statusSub.textContent = "Ready to solve with AC-3";
    statusSub.classList.remove("error");
  } else if (currentMode === "mode2") {
    statusLabel.textContent = "MODE 2: USER INPUT";
    statusSub.textContent = "Click cells and type 1-9 to build puzzle";
    statusSub.classList.remove("error");
  } else if (currentMode === "interactive") {
    statusLabel.textContent = "INTERACTIVE PLAY";
    statusSub.textContent = "Type numbers to check constraints in real-time";
    statusSub.classList.remove("error");
  }
  renderBoard();
});


// event listeners initialization
document.addEventListener("DOMContentLoaded", () => {
  initBoard();
  renderBoard(); // render the initial default puzzle

  btnGenerate.addEventListener("click", generatePuzzle);
  btnSolve.addEventListener("click", solvePuzzle);
  btnValidate.addEventListener("click", validatePuzzle);
  btnClear.addEventListener("click", () => {
    stopPlayback();
    grid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
    initialGrid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
    resetMetrics();
    renderBoard();
    statusSub.textContent = "Board cleared";
    statusSub.classList.remove("error");
  });

  btnStepFirst.addEventListener("click", () => goToStep(0));
  btnStepPrev.addEventListener("click", stepPrev);
  btnStepPlay.addEventListener("click", togglePlay);
  btnStepNext.addEventListener("click", stepNext);
  btnStepLast.addEventListener("click", () => goToStep(playbackSteps.length - 1));
  stepSlider.addEventListener("input", (e) => goToStep(parseInt(e.target.value, 10)));
  speedSelect.addEventListener("change", () => {
    if (isPlaying) {
      stopPlayback();
      startPlayback();
    }
  });
});
