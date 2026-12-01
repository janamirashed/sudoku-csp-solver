// game.js — sudoku csp controller with phase-by-phase trace, proof tree, decision stack & .log download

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
let currentMode = "mode1";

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
const btnDownloadLog = document.getElementById("btn-download-log");

// playback & tree elements
const btnStepPrev = document.getElementById("btn-step-prev");
const btnStepPlay = document.getElementById("btn-step-play");
const btnStepNext = document.getElementById("btn-step-next");
const stepSlider = document.getElementById("step-slider");
const stepCounter = document.getElementById("step-counter");
const phaseBadge = document.getElementById("phase-badge");
const speedSelect = document.getElementById("speed-select");
const stepNarrative = document.getElementById("step-narrative");
const whyTreeEl = document.getElementById("why-tree");
const searchTreeEl = document.getElementById("search-tree-svg");

// playback state
let playbackSteps = [];
let currentStepIndex = 0;
let isPlaying = false;
let playInterval = null;
let lastLogText = "";

// trace data built from the backend steps
let trace = null;
let traceStartGrid = null;
let searchTreeData = null;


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


function findConflicts(boardData) {
  const conflicts = [];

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


function initBoard() {
  boardEl.innerHTML = "";

  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const cell = document.createElement("div");
      cell.className = "sudoku-cell";
      cell.dataset.row = r;
      cell.dataset.col = c;

      if (r === 2 || r === 5) {
        cell.classList.add("cell-border-bottom");
      }

      cell.addEventListener("click", () => selectCell(r, c));
      boardEl.appendChild(cell);
    }
  }

  document.addEventListener("keydown", handleKeyDown);
}


function renderBoard(boardData = grid, view = null) {
  const activeConflicts = findConflicts(boardData);
  const conflictSet = new Set(
    activeConflicts.flatMap((cf) => [
      `${cf.cell1[0]},${cf.cell1[1]}`,
      `${cf.cell2[0]},${cf.cell2[1]}`,
    ])
  );

  // only show red conflict banner during manual editing, not mid-backtrack trace steps
  if (!view && activeConflicts.length > 0) {
    statusSub.textContent = `Conflict: Duplicate ${activeConflicts[0].val}!`;
    statusSub.classList.add("error");
  } else if (!view) {
    statusSub.classList.remove("error");
  }

  const selectedVal = (selectedCell && boardData[selectedCell.row][selectedCell.col]) || 0;
  const mrvSet = new Set(view && view.mrvCandidates ? view.mrvCandidates.map((rc) => rc[0] * COLS + rc[1]) : []);

  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const idx = r * COLS + c;
      const cell = boardEl.children[idx];
      const val = boardData[r][c];

      cell.textContent = val !== 0 ? val : "";
      cell.className = "sudoku-cell";

      if (view && val === 0) cell.appendChild(buildCandidates(view, idx));

      if (r === 2 || r === 5) {
        cell.classList.add("cell-border-bottom");
      }

      const clueGrid = view ? traceStartGrid : initialGrid;
      if (clueGrid[r][c] !== 0) {
        cell.classList.add("prefilled");
      } else if (val !== 0) {
        cell.classList.add("solved-ai");
      }

      if (selectedCell) {
        const sameRow = selectedCell.row === r;
        const sameCol = selectedCell.col === c;
        const sameBox =
          Math.floor(selectedCell.row / 3) === Math.floor(r / 3) &&
          Math.floor(selectedCell.col / 3) === Math.floor(c / 3);
        if (sameRow || sameCol || sameBox) cell.classList.add("peer-highlight");
      }

      if (selectedVal !== 0 && val === selectedVal) {
        cell.classList.add("same-number");
      }

      if (selectedCell && selectedCell.row === r && selectedCell.col === c) {
        cell.classList.add("selected");
      }

      if (mrvSet.has(idx) && view.xi !== idx) {
        cell.classList.add("mrv-candidate");
      }

      if (view && view.xi === idx) cell.classList.add("arc-xi");
      if (view && view.xj === idx) cell.classList.add("arc-xj");

      if (conflictSet.has(`${r},${c}`)) {
        cell.classList.add("conflict");
      }
    }
  }
}


function selectCell(r, c) {
  selectedCell = { row: r, col: c };
  refreshBoard();
}


async function handleKeyDown(e) {
  if (!selectedCell) return;
  const { row, col } = selectedCell;

  if (currentMode === "mode1") return;

  const isEditKey = (e.key >= "0" && e.key <= "9") || e.key === "Backspace" || e.key === "Delete";
  if (trace && isEditKey) clearTrace();

  if (e.key >= "1" && e.key <= "9") {
    const val = parseInt(e.key, 10);
    grid[row][col] = val;
    renderBoard();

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

    if (res.trace && res.trace.log_text) {
      lastLogText = res.trace.log_text;
      btnDownloadLog.disabled = false;
    }

    if (res.trace && res.trace.steps && res.trace.steps.length > 0) {
      playbackSteps = res.trace.steps;
      traceStartGrid = grid.map((row) => [...row]);
      trace = buildTrace(playbackSteps, traceStartGrid);
      searchTreeData = res.trace.tree || null;
      stepSlider.max = playbackSteps.length - 1;
      stepSlider.value = 0;
      goToStep(0);
      statusSub.textContent = "Solved! Use playback bar or .log";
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


function downloadLogFile() {
  if (!lastLogText) return;
  const blob = new Blob([lastLogText], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "ac3_trace.log";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}


function resetMetrics() {
  statTime.textContent = "—";
  statRevisions.textContent = "—";
  statPrunings.textContent = "—";
  statBacktracks.textContent = "—";
  playbackSteps = [];
  stepSlider.max = 0;
  stepSlider.value = 0;
  stepCounter.textContent = "Step 0 / 0";
  setPhaseBadge("IDLE", "phase-idle");
  clearTrace();
}


function setPhaseBadge(label, cls) {
  if (!phaseBadge) return;
  phaseBadge.textContent = label;
  phaseBadge.className = `phase-badge ${cls}`;
}


function updatePhaseBadge(step, index) {
  const inSearch = index >= trace.searchStart;
  switch (step.step_type) {
    case "PHASE_INITIAL_AC3":
      setPhaseBadge("PHASE 1: INITIAL AC-3", "phase-ac3");
      break;
    case "PHASE_SEARCH_START":
      setPhaseBadge("PHASE 2: MAC SEARCH", "phase-search");
      break;
    case "SELECT_VARIABLE":
      setPhaseBadge("PHASE 2: MRV + DEGREE", "phase-search");
      break;
    case "ORDER_VALUES":
      setPhaseBadge("PHASE 2: LCV ORDERING", "phase-search");
      break;
    case "SEARCH_ASSIGN":
      setPhaseBadge("PHASE 2: ASSIGN GUESS", "phase-assign");
      break;
    case "MAC_PROPAGATE":
      setPhaseBadge("PHASE 2: POST-ASSIGN AC-3", "phase-mac");
      break;
    case "AC3_REVISE":
    case "SINGLETON_ASSIGNED":
      setPhaseBadge(inSearch ? "PHASE 2: POST-ASSIGN AC-3" : "PHASE 1: INITIAL AC-3", inSearch ? "phase-mac" : "phase-ac3");
      break;
    case "DOMAIN_WIPEOUT":
    case "BACKTRACK":
      setPhaseBadge("DEAD END / BACKTRACK", "phase-backtrack");
      break;
    case "SOLVED":
      setPhaseBadge("SOLVED", "phase-solved");
      break;
    default:
      setPhaseBadge("TRACE", "phase-idle");
  }
}


function goToStep(index) {
  if (index < 0 || index >= playbackSteps.length) return;
  currentStepIndex = index;
  stepSlider.value = index;
  stepCounter.textContent = `Step ${index + 1} / ${playbackSteps.length}`;

  const step = playbackSteps[index];
  stepNarrative.textContent = describeStep(step, index);

  if (!trace) {
    renderBoard(grid);
    return;
  }

  updatePhaseBadge(step, index);

  const domains = trace.timeline[index];
  const mrvCandidates =
    step.step_type === "SELECT_VARIABLE" && step.metadata && step.metadata.candidates
      ? step.metadata.candidates.map((c) => c.cell)
      : [];

  const view = {
    domains,
    xi: step.cell ? idxOf(step.cell) : null,
    xj: step.peer_cell ? idxOf(step.peer_cell) : null,
    removed: step.step_type === "AC3_REVISE" ? step.removed_values : [],
    mrvCandidates,
  };
  renderBoard(domainsToGrid(domains), view);
  renderWhy(step, index);
  renderSearchTree(searchTreeData, index);
}


function refreshBoard() {
  if (trace && playbackSteps.length) goToStep(currentStepIndex);
  else renderBoard();
}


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


// ---------------------------------------------------------------------------
// trace + "why" deduction proof + decision call stack tree
// ---------------------------------------------------------------------------

const cellName = (i) => `R${Math.floor(i / COLS) + 1}C${(i % COLS) + 1}`;
const idxOf = (rc) => rc[0] * COLS + rc[1];
const popcount = (m) => { let n = 0; while (m) { n += m & 1; m >>= 1; } return n; };
const bitsToList = (m) => { const l = []; for (let d = 1; d <= 9; d++) if (m & (1 << (d - 1))) l.push(d); return l; };

function buildTrace(steps, startGrid) {
  const cur = new Uint16Array(81);
  const isClue = new Array(81).fill(false);
  for (let i = 0; i < 81; i++) {
    const v = startGrid[Math.floor(i / 9)][i % 9];
    if (v) { cur[i] = 1 << (v - 1); isClue[i] = true; } else cur[i] = 0x1ff;
  }

  const timeline = [];
  const reasons = Array.from({ length: 81 }, () => new Map());
  const assignedAt = new Int32Array(81).fill(-1);
  let searchStart = Infinity;

  steps.forEach((s, i) => {
    if ((s.step_type === "PHASE_SEARCH_START" || s.step_type === "SELECT_VARIABLE" || s.step_type === "SEARCH_ASSIGN") && searchStart === Infinity) {
      searchStart = i;
    }

    if (s.domains_snapshot) {
      for (const key in s.domains_snapshot) {
        const [r, c] = key.split(",").map(Number);
        let m = 0;
        for (const d of s.domains_snapshot[key]) m |= 1 << (d - 1);
        cur[r * 9 + c] = m;
      }
      if (s.step_type === "SEARCH_ASSIGN" && s.cell) {
        const x = idxOf(s.cell);
        assignedAt[x] = i;
        reasons[x].set(0, { type: "guess", step: i, val: s.value, depth: s.metadata && s.metadata.depth });
      }
    } else if (s.step_type === "AC3_REVISE" && s.cell) {
      const x = idxOf(s.cell);
      for (const v of s.removed_values) {
        cur[x] &= ~(1 << (v - 1));
        reasons[x].set(v, { type: "prune", step: i, peer: idxOf(s.peer_cell), inSearch: i >= searchStart });
      }
    } else if (s.step_type === "DOMAIN_WIPEOUT" && s.cell) {
      cur[idxOf(s.cell)] = 0;
    }
    timeline.push(cur.slice());
  });

  return { timeline, reasons, assignedAt, isClue, searchStart };
}

function domainsToGrid(domains) {
  const g = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
  for (let i = 0; i < 81; i++) {
    if (popcount(domains[i]) === 1) g[Math.floor(i / 9)][i % 9] = bitsToList(domains[i])[0];
  }
  return g;
}

function buildCandidates(view, i) {
  const box = document.createElement("div");
  box.className = "cands";
  const mask = view.domains[i];
  const removed = i === view.xi ? view.removed : [];
  for (let d = 1; d <= 9; d++) {
    const span = document.createElement("span");
    if (removed.includes(d)) {
      span.className = "cand removed";
      span.textContent = d;
    } else if (mask & (1 << (d - 1))) {
      span.className = "cand";
      span.textContent = d;
    }
    box.appendChild(span);
  }
  return box;
}

function describeStep(step, index) {
  const name = step.cell ? cellName(idxOf(step.cell)) : "";
  const peer = step.peer_cell ? cellName(idxOf(step.peer_cell)) : "";
  const inSearch = trace && index >= trace.searchStart;

  switch (step.step_type) {
    case "PHASE_INITIAL_AC3":
      return `Phase 1 (Initial AC-3): Enforcing arc consistency across all ${step.metadata.total_arcs} peer arcs for ${step.metadata.empty_cells} empty cells before any assignments.`;
    case "PHASE_SEARCH_START":
      return `Initial AC-3 finished with ${step.metadata.remaining_cells} undecided cells. Entering Phase 2: Backtracking Search with MRV, Degree, LCV & MAC.`;
    case "SELECT_VARIABLE": {
      const top = step.metadata.candidates[0];
      return `MRV + Degree Heuristic: Picked ${name} (${top.mrv} candidates {${top.domain.join(", ")}}, ${top.degree} unassigned peers) out of ${step.metadata.unassigned_count} undecided cells.`;
    }
    case "ORDER_VALUES": {
      const scores = step.metadata.lcv_scores.map((s) => `${s.value} (${s.eliminations} peer hits)`).join(", ");
      return `LCV Value Ordering for ${name}: Ranked candidates from least to most constraining → ${scores}.`;
    }
    case "SEARCH_ASSIGN":
      return `Depth ${step.metadata.depth} Assignment (option ${step.metadata.rank}/${step.metadata.total_options}): Tentatively set ${name} = ${step.value}.`;
    case "MAC_PROPAGATE":
      return `Maintaining Arc Consistency (MAC): Running AC-3 on the 20 arcs pointing into ${name} to propagate ${name} = ${step.value}.`;
    case "AC3_REVISE": {
      const v = step.removed_values[0];
      const ctx = inSearch ? "[Post-Assignment AC-3]" : "[Initial AC-3]";
      return `${ctx} ${name} cannot be ${v} because peer ${peer} is fixed to ${v}. Remaining domain: {${step.domain_after.join(", ") || "∅"}}.`;
    }
    case "SINGLETON_ASSIGNED":
      return `Domain Collapse: ${name} is down to a single candidate, so ${name} = ${step.value} is deduced!`;
    case "DOMAIN_WIPEOUT":
      return `Domain Wipeout! ${name} lost its last candidate because it clashed with peer ${peer}.`;
    case "BACKTRACK":
      return `Backtrack (Depth ${step.metadata.depth}): ${name} = ${step.value} failed (${step.metadata.reason}). Restoring domains and trying next LCV value.`;
    case "SOLVED":
      return `Solved! All 81 cells have unique singleton domains satisfying all Sudoku constraints.`;
    default:
      return step.description || step.step_type;
  }
}

// explains the current step, heuristic ranking, or any clicked cell's full deduction proof tree
function renderWhy(step, index) {
  whyTreeEl.innerHTML = "";

  if (step.step_type === "SELECT_VARIABLE" && step.metadata && step.metadata.candidates) {
    const title = document.createElement("div");
    title.className = "tree-subtitle";
    title.textContent = "MRV + DEGREE CANDIDATE COMPARISON (RUNNERS-UP OUTLINED IN PURPLE ON BOARD)";
    whyTreeEl.appendChild(title);

    const list = document.createElement("div");
    list.className = "heuristic-list";
    step.metadata.candidates.forEach((c, idx) => {
      const row = document.createElement("div");
      row.className = idx === 0 ? "why-row why-winner" : "why-row";
      const name = cellName(c.cell[0] * COLS + c.cell[1]);
      row.innerHTML =
        `<strong>${idx === 0 ? "★ " : ""}${name}</strong> — ` +
        `MRV size: <b>${c.mrv}</b> {${c.domain.join(", ")}} &nbsp;|&nbsp; ` +
        `Degree: <b>${c.degree}</b>` +
        (idx === 0 ? ` <span class="why-tag derived">SELECTED</span>` : "");
      list.appendChild(row);
    });
    whyTreeEl.appendChild(list);
    return;
  }

  if (step.step_type === "ORDER_VALUES" && step.metadata && step.metadata.lcv_scores) {
    const title = document.createElement("div");
    title.className = "tree-subtitle";
    title.textContent = `LCV VALUE ORDERING FOR ${cellName(idxOf(step.cell))}`;
    whyTreeEl.appendChild(title);

    const list = document.createElement("div");
    list.className = "heuristic-list";
    step.metadata.lcv_scores.forEach((item, idx) => {
      const row = document.createElement("div");
      row.className = idx === 0 ? "why-row why-winner" : "why-row";
      row.innerHTML =
        `<strong>#${idx + 1}: Value ${item.value}</strong> — ` +
        `eliminates <b>${item.eliminations}</b> peer option(s)` +
        (idx === 0 ? ` <span class="why-tag derived">TRIED FIRST</span>` : "");
      list.appendChild(row);
    });
    whyTreeEl.appendChild(list);
    return;
  }

  const subtitle = document.createElement("div");
  subtitle.className = "tree-subtitle";
  subtitle.textContent = "WHY THIS STEP? (CLICK A DEDUCED CELL TO EXPAND ITS PROOF)";
  whyTreeEl.appendChild(subtitle);

  const picked = selectedCell ? idxOf([selectedCell.row, selectedCell.col]) : null;
  if (picked !== null && !trace.isClue[picked] && popcount(trace.timeline[index][picked]) === 1) {
    whyTreeEl.appendChild(buildCellProof(picked, index, new Set()));
    return;
  }

  const root = document.createElement("div");
  root.className = "why-row why-root";
  const kid = document.createElement("div");
  kid.className = "why-row why-indent";

  if (step.step_type === "AC3_REVISE") {
    const v = step.removed_values[0];
    root.textContent = `${cellName(idxOf(step.cell))} cannot be ${v}`;
    kid.textContent = `because ${cellName(idxOf(step.peer_cell))} is fixed to ${v}` +
      (index >= trace.searchStart ? " during post-assignment AC-3 propagation" : "");
  } else if (step.step_type === "SINGLETON_ASSIGNED") {
    whyTreeEl.appendChild(buildCellProof(idxOf(step.cell), index, new Set()));
    return;
  } else if (step.step_type === "SEARCH_ASSIGN") {
    root.textContent = `Depth ${step.metadata.depth} Guess: ${cellName(idxOf(step.cell))} = ${step.value}`;
    kid.textContent = "Chosen first by MRV+Degree variable selection & LCV value ordering";
  } else if (step.step_type === "BACKTRACK") {
    root.textContent = `Backtracked on ${cellName(idxOf(step.cell))} = ${step.value} (Depth ${step.metadata.depth})`;
    kid.textContent = `Reason: ${step.metadata.reason}`;
  } else {
    root.textContent = describeStep(step, index);
    whyTreeEl.appendChild(root);
    return;
  }
  whyTreeEl.append(root, kid);
}

function buildCellProof(i, atStep, seen) {
  const wrap = document.createElement("div");
  const val = bitsToList(trace.timeline[atStep][i])[0];
  const head = document.createElement("div");
  head.className = "why-row why-root";
  head.textContent = `${cellName(i)} = ${val}`;
  wrap.appendChild(head);

  if (seen.has(i)) return wrap;
  seen.add(i);

  const kids = document.createElement("div");
  kids.className = "why-kids";
  const guess = trace.reasons[i].get(0);
  if (guess && guess.step <= atStep && guess.val === val) {
    const g = document.createElement("div");
    g.className = "why-row";
    g.textContent = `assigned by depth-${guess.depth || 1} search branch (click any solved cell on the board to inspect its chain)`;
    kids.appendChild(g);
    wrap.appendChild(kids);
    return wrap;
  }

  for (let d = 1; d <= 9; d++) {
    if (d === val) continue;
    const r = trace.reasons[i].get(d);
    if (!r || r.step > atStep) continue;
    const p = r.peer;

    if (trace.isClue[p]) {
      const leaf = document.createElement("div");
      leaf.className = "why-row";
      leaf.innerHTML = `not ${d}: ${cellName(p)} = ${d} <span class="why-tag clue">clue</span>`;
      kids.appendChild(leaf);
    } else {
      const det = document.createElement("details");
      det.className = "why-node";
      const sum = document.createElement("summary");
      sum.innerHTML = `not ${d}: ${cellName(p)} = ${d} <span class="why-tag derived">derived</span>`;
      det.appendChild(sum);
      det.addEventListener("toggle", () => {
        if (det.open && det.childElementCount === 1) {
          det.appendChild(buildCellProof(p, trace.assignedAt[p] >= 0 ? trace.assignedAt[p] : r.step, new Set(seen)));
        }
      });
      kids.appendChild(det);
    }
  }
  wrap.appendChild(kids);
  return wrap;
}

// compact indented decision call stack (click any guess node to jump to its step)
function renderSearchTree(root, currentStep) {
  searchTreeEl.innerHTML = "";
  if (!root || !root.children || root.children.length === 0) {
    const msg = document.createElement("div");
    msg.className = "tree-subtitle";
    msg.textContent = "DECISION CALL STACK: Solved purely by Initial AC-3 — zero guesses needed!";
    searchTreeEl.appendChild(msg);
    return;
  }

  const title = document.createElement("div");
  title.className = "tree-subtitle";
  title.textContent = "DECISION CALL STACK / SEARCH TREE (CLICK ANY GUESS TO JUMP)";
  searchTreeEl.appendChild(title);

  const legend = document.createElement("div");
  legend.className = "tree-legend";
  legend.innerHTML =
    `<span class="legend-item"><span class="legend-dot dot-ok"></span>Valid Path</span>` +
    `<span class="legend-item"><span class="legend-dot dot-fail"></span>Backtracked</span>`;
  searchTreeEl.appendChild(legend);

  const container = document.createElement("div");
  container.className = "tree-outline";

  function buildList(nodes) {
    const ul = document.createElement("div");
    ul.className = "dtree-kids";
    nodes.forEach((n) => {
      const item = document.createElement("div");
      item.className = "dtree-item";

      const row = document.createElement("div");
      const isActive = n.step_index === currentStep;
      const isBacktrack = n.status === "backtrack";
      row.className = `dtree-row ${isBacktrack ? "dtree-fail" : "dtree-ok"} ${isActive ? "dtree-active" : ""}`;

      const cName = n.cell ? cellName(n.cell[0] * COLS + n.cell[1]) : "ROOT";
      row.innerHTML =
        `<span class="dtree-depth">D${n.depth}</span>` +
        `<span class="dtree-assign">${cName} = ${n.value}</span>` +
        `<span class="dtree-badge ${isBacktrack ? "badge-fail" : "badge-ok"}">` +
        `${isBacktrack ? "✗ BACKTRACK: " + (n.reason || "dead end") : "✓ VALID PATH"}</span>`;

      if (typeof n.step_index === "number") {
        row.addEventListener("click", (e) => {
          e.stopPropagation();
          goToStep(n.step_index);
        });
      }

      item.appendChild(row);
      if (n.children && n.children.length > 0) {
        item.appendChild(buildList(n.children));
      }
      ul.appendChild(item);
    });
    return ul;
  }

  const rootChildren = buildList(root.children);
  rootChildren.className = "dtree-root-kids";
  container.appendChild(rootChildren);
  searchTreeEl.appendChild(container);
}

function clearTrace() {
  trace = null;
  traceStartGrid = null;
  searchTreeData = null;
  lastLogText = "";
  btnDownloadLog.disabled = true;
  playbackSteps = [];
  whyTreeEl.innerHTML = "";
  searchTreeEl.innerHTML = "";
}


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
  refreshBoard();
});


document.addEventListener("DOMContentLoaded", () => {
  initBoard();
  renderBoard();

  btnGenerate.addEventListener("click", generatePuzzle);
  btnSolve.addEventListener("click", solvePuzzle);
  btnValidate.addEventListener("click", validatePuzzle);
  btnDownloadLog.addEventListener("click", downloadLogFile);
  btnClear.addEventListener("click", () => {
    stopPlayback();
    grid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
    initialGrid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
    resetMetrics();
    renderBoard();
    statusSub.textContent = "Board cleared";
    statusSub.classList.remove("error");
  });

  btnStepPrev.addEventListener("click", stepPrev);
  btnStepPlay.addEventListener("click", togglePlay);
  btnStepNext.addEventListener("click", stepNext);
  stepSlider.addEventListener("input", (e) => goToStep(parseInt(e.target.value, 10)));
  speedSelect.addEventListener("change", () => {
    if (isPlaying) {
      stopPlayback();
      startPlayback();
    }
  });
});