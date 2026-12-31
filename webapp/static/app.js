const $ = (selector) => document.querySelector(selector);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

const EMPTY = ".".repeat(81);
const rowOf = (i) => Math.floor(i / 9);
const boxOf = (i) => Math.floor(rowOf(i) / 3) * 3 + Math.floor((i % 9) / 3);
const PEERS = Array.from({ length: 81 }, (_, i) =>
  Array.from({ length: 81 }, (_, j) => j).filter(
    (j) => j !== i && (rowOf(j) === rowOf(i) || j % 9 === i % 9 || boxOf(j) === boxOf(i)),
  ),
);
const HOUSE = {
  row: (i) => rowOf(i),
  column: (i) => i % 9,
  block: (i) => boxOf(i),
};

const state = {
  given: EMPTY,
  filled: EMPTY,
  status: "ok",
  steps: [],
  mistakes: [],
  conflicts: [],
  index: 0, // how many steps are made
  notes: false,
  source: null, // { blob } or { example }
  abort: null,
  scans: 0, // counts scans, so a cancelled one can tell it is no longer wanted
  revision: 0, // counts boards, so a late answer for an older board is dropped
  camera: 0, // counts camera sessions, so a cancelled capture is dropped
  checked: null, // the last board the server analysed, to return to when a correction fails
  photoUrl: "",
  playing: 0,
  selected: -1,
};

// The grid

const grid = $("#grid");
const cells = [];
const links = document.createElementNS("http://www.w3.org/2000/svg", "svg");

function buildGrid() {
  const boxes = Array.from({ length: 9 }, () => {
    const box = document.createElement("div");
    box.className = "box";
    grid.append(box);
    return box;
  });
  for (let i = 0; i < 81; i++) {
    const cell = document.createElement("button");
    cell.className = "cell";
    cell.style.setProperty("--n", rowOf(i) + (i % 9));
    const notes = [1, 2, 3, 4, 5, 6, 7, 8, 9].map((d) => `<i class="note">${d}</i>`);
    cell.innerHTML = `<span class="digit"></span><span class="notes">${notes.join("")}</span>`;
    cell.addEventListener("click", (event) => {
      event.stopPropagation();
      openNumpad(i);
    });
    cells.push(cell);
    boxes[boxOf(i)].append(cell);
  }
  links.classList.add("links");
  grid.append(links);
}

/** The digits and candidates after `index` steps. */
function modelAt(index) {
  const values = new Array(81).fill(0);
  const kind = new Array(81).fill("");
  for (let i = 0; i < 81; i++) {
    if (state.given[i] !== ".") [values[i], kind[i]] = [+state.given[i], "given"];
    else if (state.filled[i] !== ".") [values[i], kind[i]] = [+state.filled[i], "filled"];
  }
  const candidates = values.map((value, i) => {
    const seen = new Set(PEERS[i].map((j) => values[j]));
    return new Set(value ? [] : [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((d) => !seen.has(d)));
  });
  for (const step of state.steps.slice(0, index)) {
    for (const [r, c, d] of step.placements) {
      const i = r * 9 + c;
      [values[i], kind[i]] = [d, "solved"];
      candidates[i].clear();
      for (const j of PEERS[i]) candidates[j].delete(d);
    }
    for (const [r, c, d] of step.eliminations) candidates[r * 9 + c].delete(d);
  }
  return { values, kind, candidates };
}

const currentStep = () => (state.status === "mistakes" ? undefined : state.steps[state.index]);

/** Show the board. With `previous`, animate what changed since that model. */
function paint(previous) {
  const model = modelAt(state.index);
  const step = currentStep();
  const marks = cells.map(() => new Set());
  const ghost = new Map();
  const out = new Set();
  let origin = -1;

  if (step) {
    for (const [kindOfHouse, id] of step.houses) {
      for (let i = 0; i < 81; i++) if (HOUSE[kindOfHouse](i) === id) marks[i].add("house");
    }
    for (const [r, c] of step.cells) marks[r * 9 + c].add("pattern");
    for (const [r, c, d] of step.eliminations) {
      marks[r * 9 + c].add("losing");
      out.add(`${r * 9 + c}:${d}`);
    }
    for (const [r, c, d] of step.placements) {
      marks[r * 9 + c].add("target");
      ghost.set(r * 9 + c, d);
      // For a digit with one place left in a house, show what blocks the other places.
      if (step.technique === "Single Position") {
        for (let i = 0; i < 81; i++) if (model.values[i] === d) marks[i].add("same");
      }
    }
    origin = step.placements.length
      ? step.placements[0][0] * 9 + step.placements[0][1]
      : step.cells.length
        ? step.cells[0][0] * 9 + step.cells[0][1]
        : -1;
  }
  const wrong = state.status === "mistakes" ? state.mistakes : state.conflicts;
  for (const [r, c] of wrong) marks[r * 9 + c].add("wrong");

  cells.forEach((cell, i) => {
    const value = model.values[i];
    const involved = marks[i].has("pattern") || marks[i].has("losing");
    const noted = !value && !ghost.has(i) && (state.notes || involved) && state.status !== "mistakes";
    const classes = ["cell", model.kind[i], ...marks[i]];
    if (marks[i].size) classes.push("lit");
    if (noted) classes.push("noted");
    if (i === state.selected) classes.push("selected");
    if (previous && !previous.values[i] && value) classes.push("stamp");
    cell.className = classes.filter(Boolean).join(" ");
    cell.firstChild.textContent = value || ghost.get(i) || "";
    cell.setAttribute("aria-label", `Row ${rowOf(i) + 1}, column ${(i % 9) + 1}: ${value || "empty"}`);
    const distance = origin < 0 ? 0 : Math.max(Math.abs(rowOf(i) - rowOf(origin)), Math.abs((i % 9) - (origin % 9)));
    cell.style.setProperty("--d", marks[i].size ? distance : 0);

    cell.lastChild.childNodes.forEach((note, n) => {
      const d = n + 1;
      const on = model.candidates[i].has(d);
      const gone = previous && previous.candidates[i].has(d) && !on && !value;
      const key = on && marks[i].has("pattern") && step.digits.includes(d) && !out.has(`${i}:${d}`);
      note.className = ["note", on && "on", key && "key", out.has(`${i}:${d}`) && "out", gone && "gone"]
        .filter(Boolean)
        .join(" ");
    });
    // Show a candidate that was just removed while it drops out of the cell.
    if (previous && !value && [...previous.candidates[i]].some((d) => !model.candidates[i].has(d))) {
      cell.classList.add("leaving");
    }
  });

  grid.classList.toggle("focus", Boolean(step));
  drawLinks(step);
  renderCard(step, model);

  const total = state.steps.length;
  $("#back").disabled = state.index === 0;
  $("#next").disabled = !step;
  $("#play").disabled = !step;
  $("#meter").style.width = `${total ? (state.index / total) * 100 : 0}%`;
  $("#count").textContent = total && state.status !== "mistakes" ? `${state.index} / ${total}` : "";
  return model;
}

function drawLinks(step) {
  const size = grid.clientWidth;
  links.setAttribute("viewBox", `0 0 ${size} ${size}`);
  const centre = ([r, c]) => {
    const cell = cells[r * 9 + c];
    return [cell.offsetLeft + cell.offsetWidth / 2, cell.offsetTop + cell.offsetHeight / 2];
  };
  const gap = (cells[0].offsetWidth || 1) * 0.3;
  links.innerHTML = (step?.links ?? [])
    .map(([from, to], i) => {
      const [x1, y1] = centre(from);
      const [x2, y2] = centre(to);
      const length = Math.hypot(x2 - x1, y2 - y1) || 1;
      const [dx, dy] = [((x2 - x1) / length) * gap, ((y2 - y1) / length) * gap];
      return `<line pathLength="1" style="--i:${i}" x1="${x1 + dx}" y1="${y1 + dy}" x2="${x2 - dx}" y2="${y2 - dy}"/>`;
    })
    .join("");
}

// The card that explains the move

const MESSAGES = {
  conflict: ["A digit appears twice", "Tap a cell to correct it."],
  unsolvable: ["No solution", "A digit may be misread. Tap a cell to correct it."],
  ambiguous: ["More than one solution", "A digit may be missing. Tap a cell to add it."],
};

function renderCard(step, model) {
  if (state.status === "wait") return; // the card stays until the answer is in
  let key;
  let html;
  const chip = (level, text) => `<div class="chip" data-level="${level}"><i></i>${text}</div>`;
  if (state.status === "mistakes") {
    const n = state.mistakes.length;
    key = "mistakes";
    html = `${chip("alert", "Check")}
      <div class="headline">${n} ${n === 1 ? "digit does" : "digits do"} not fit</div>
      <p class="why">${n === 1 ? "It clashes" : "They clash"} with the solution of the printed puzzle.</p>
      <button class="secondary" id="fix">Remove ${n === 1 ? "it" : "them"}</button>`;
  } else if (step) {
    key = `step-${state.index}`;
    let headline;
    if (step.placements.length) {
      const [r, c, d] = step.placements[0];
      headline = `<b>${d}</b><small>row ${r + 1} · column ${c + 1}</small>`;
    } else {
      const digits = [...new Set(step.eliminations.map(([, , d]) => d))].sort();
      const count = new Set(step.eliminations.map(([r, c]) => r * 9 + c)).size;
      headline = `${digits.map((d) => `<b class="cut">${d}</b>`).join("")}
        <small>out of ${count} ${count === 1 ? "cell" : "cells"}</small>`;
    }
    const warning = state.status === "ambiguous" ? `<p class="why">${MESSAGES.ambiguous.join(". ")}</p>` : "";
    html = `${chip(step.level, step.technique)}<div class="headline">${headline}</div>
      <p class="why">${step.reason}</p>${warning}`;
  } else if (MESSAGES[state.status]) {
    const [title, text] = MESSAGES[state.status];
    key = state.status;
    html = `${chip("alert", "Check")}<div class="headline">${title}</div><p class="why">${text}</p>`;
  } else {
    const moves = state.steps.length;
    key = "solved";
    html = `${chip("easy", "Done")}<div class="headline">Solved</div>
      <p class="why">${moves ? `In ${moves} ${moves === 1 ? "move" : "moves"}.` : "Nothing left to do."}</p>`;
    if (model.values.some((value) => !value)) {
      key = "stuck";
      html = `${chip("alert", "Check")}<div class="headline">Stuck</div><p class="why">${MESSAGES.unsolvable[1]}</p>`;
    }
  }
  const card = $("#card");
  if (card.dataset.key !== key) {
    card.dataset.key = key;
    card.innerHTML = html;
  }
}

// Moving through the steps

function next() {
  if (!currentStep()) return stop();
  const previous = modelAt(state.index);
  state.index++;
  const model = paint(previous);
  if (state.index === state.steps.length) {
    stop();
    if (model.values.every(Boolean)) celebrate(state.steps.at(-1));
  }
}

function back() {
  if (state.index === 0) return;
  stop();
  state.index--;
  grid.classList.remove("done");
  paint();
}

function stop() {
  clearInterval(state.playing);
  state.playing = 0;
  $("#play").classList.remove("playing");
}

function togglePlay() {
  if (state.playing) return stop();
  if (!currentStep()) return;
  $("#play").classList.add("playing");
  next();
  state.playing = setInterval(next, 900);
}

function celebrate(lastStep) {
  const [r, c] = lastStep?.placements[0] ?? [4, 4];
  cells.forEach((cell, i) => {
    cell.style.setProperty("--w", Math.abs(rowOf(i) - r) + Math.abs((i % 9) - c));
  });
  grid.classList.add("done");
  setTimeout(() => grid.classList.remove("done"), 2200);
  if (reducedMotion) return;

  const box = grid.getBoundingClientRect();
  const colours = ["var(--accent)", "var(--solve)", "var(--pen)", "var(--ink)"];
  for (let k = 0; k < 40; k++) {
    const piece = document.createElement("span");
    piece.className = "confetti";
    piece.textContent = (k % 9) + 1;
    piece.style.color = colours[k % 4];
    piece.style.left = `${box.left + box.width / 2}px`;
    piece.style.top = `${box.top + box.height / 2}px`;
    document.body.append(piece);
    const angle = Math.random() * Math.PI * 2;
    const reach = 140 + Math.random() * 300;
    const x = Math.cos(angle) * reach;
    const y = Math.sin(angle) * reach + 140;
    piece
      .animate(
        [
          { transform: "translate(-50%, -50%) scale(0.3)", opacity: 1 },
          { opacity: 1, offset: 0.7 },
          {
            transform: `translate(calc(-50% + ${x}px), calc(-50% + ${y}px)) rotate(${Math.random() * 720 - 360}deg)`,
            opacity: 0,
          },
        ],
        { duration: 1200 + Math.random() * 800, easing: "cubic-bezier(0.1, 0.7, 0.3, 1)" },
      )
      .finished.then(() => piece.remove());
  }
}

async function fixMistakes() {
  if (state.status !== "mistakes") return;
  const revision = state.revision;
  const wrong = state.mistakes.map(([r, c]) => r * 9 + c);
  for (const i of wrong) cells[i].classList.add("vanish");
  await sleep(reducedMotion ? 0 : 450);
  if (revision !== state.revision) return;
  state.filled = [...state.filled].map((digit, i) => (wrong.includes(i) ? "." : digit)).join("");
  state.mistakes = [];
  state.conflicts = [];
  state.status = "ok";
  remember();
  paint();
}

function remember() {
  const { given, filled, status, steps, mistakes, conflicts } = state;
  state.checked = { given, filled, status, steps, mistakes, conflicts };
}

// Loading a puzzle

function load(analysis) {
  stop();
  closeNumpad();
  state.revision++;
  Object.assign(state, {
    given: analysis.given,
    filled: analysis.filled,
    status: analysis.status,
    steps: analysis.steps,
    mistakes: analysis.mistakes,
    conflicts: analysis.conflicts,
    index: 0,
  });
  remember();
  $("#card").dataset.key = "";
  grid.classList.remove("done");
  paint();
  if (state.mistakes.length || state.conflicts.length) {
    setTimeout(() => {
      for (const cell of cells) if (cell.classList.contains("wrong")) cell.classList.add("shake");
    }, 700);
  }
}

function go(stage) {
  const update = () => {
    document.body.dataset.stage = stage;
  };
  if (!document.startViewTransition || reducedMotion) {
    update();
    return Promise.resolve();
  }
  return document.startViewTransition(update).updateCallbackDone.catch(() => {});
}

async function scan(source, fresh = false) {
  stop();
  state.abort?.abort();
  state.revision++;
  const scanId = ++state.scans;
  const current = () => scanId === state.scans;
  if (source !== state.source) {
    if (state.photoUrl.startsWith("blob:")) URL.revokeObjectURL(state.photoUrl);
    state.photoUrl = source.example ? source.example.image : URL.createObjectURL(source.blob);
    state.source = source;
  }
  for (const id of ["#shot", "#thumb-img", "#lightbox-img"]) $(id).src = state.photoUrl;
  await go("scan");
  for (const image of document.querySelectorAll(".polaroid img")) image.style.viewTransitionName = "";

  const started = performance.now();
  const clock = setInterval(() => {
    $("#scan-time").textContent = `${Math.round((performance.now() - started) / 1000)}s`;
  }, 250);
  $("#scan-time").textContent = "";
  state.abort = new AbortController();
  try {
    const query = new URLSearchParams();
    if (source.example) query.set("example", source.example.id);
    if (fresh) query.set("fresh", "1");
    const request = fetch(`/api/scan?${query}`, {
      method: "POST",
      signal: state.abort.signal,
      ...(source.blob && { headers: { "Content-Type": "image/jpeg" }, body: source.blob }),
    });
    const [response] = await Promise.all([request, sleep(900)]);
    const analysis = await response.json();
    if (!current()) return;
    if (!response.ok) throw new Error(analysis.error);
    load(analysis);
    await go("board");
    paint();
    grid.classList.add("deal");
    setTimeout(() => grid.classList.remove("deal"), 1400);
  } catch (failure) {
    if (!current()) return;
    if (failure.name !== "AbortError") toast(failure.message || "Something went wrong");
    await go("home");
  } finally {
    clearInterval(clock);
  }
}

function home() {
  stop();
  closeNumpad();
  state.scans++;
  state.revision++;
  state.abort?.abort();
  go("home");
}

/** Shrink a photo and turn it into a JPEG, which also drops its metadata. */
async function toJpeg(file) {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  const scale = Math.min(1, 1800 / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.9));
}

async function scanFile(file) {
  if (!file) return;
  // Opening a large photo takes a moment: drop it when another scan started since.
  const ticket = ++state.scans;
  let blob;
  try {
    blob = await toJpeg(file);
  } catch {
    if (ticket === state.scans) toast("That file is not a photo I can open");
    return;
  }
  if (ticket === state.scans) scan({ blob });
}

// Correcting a cell

const numpad = $("#numpad");

function openNumpad(i) {
  stop();
  if (state.selected === i) return closeNumpad();
  state.selected = i;
  paint();
  numpad.hidden = false;
  const cell = cells[i].getBoundingClientRect();
  const width = numpad.offsetWidth;
  const below = cell.bottom + numpad.offsetHeight + 12 < innerHeight;
  const left = Math.min(Math.max(8, cell.left + cell.width / 2 - width / 2), innerWidth - width - 8);
  numpad.style.left = `${left + scrollX}px`;
  numpad.style.top = `${(below ? cell.bottom + 8 : cell.top - numpad.offsetHeight - 8) + scrollY}px`;
}

function closeNumpad() {
  if (state.selected < 0) return;
  state.selected = -1;
  numpad.hidden = true;
  paint();
}

async function edit(i, digit) {
  const replace = (text, char) => text.slice(0, i) + char + text.slice(i + 1);
  // Show the correction at once, so that the next one builds on it.
  Object.assign(state, {
    given: replace(state.given, digit || "."),
    filled: replace(state.filled, "."),
    status: "wait",
    steps: [],
    mistakes: [],
    conflicts: [],
    index: 0,
  });
  const revision = ++state.revision;
  const body = { given: state.given, filled: state.filled };
  stop();
  closeNumpad();
  try {
    const response = await fetch("/api/solve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const analysis = await response.json();
    if (revision !== state.revision) return;
    if (!response.ok) throw new Error(analysis.error);
    load(analysis);
  } catch (failure) {
    if (revision !== state.revision) return;
    // Back to the last board that was checked.
    Object.assign(state, state.checked, { index: 0 });
    state.revision++;
    paint();
    toast(failure.message || "Something went wrong");
  }
}

// The camera

const camera = $("#camera");
const video = $("#video");

async function openCamera() {
  try {
    video.srcObject = await navigator.mediaDevices.getUserMedia({
      audio: false,
      video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } },
    });
  } catch {
    toast("No camera to use here. Upload a photo instead.");
    return;
  }
  camera.showModal();
  await video.play();
}

function closeCamera() {
  state.camera++;
  $("#shutter").disabled = false;
  $(".flash").classList.remove("fire");
  video.srcObject?.getTracks().forEach((track) => track.stop());
  video.srcObject = null;
  if (camera.open) camera.close();
}

async function takePhoto() {
  if (!video.videoWidth || $("#shutter").disabled) return;
  const session = state.camera;
  $("#shutter").disabled = true;
  // The viewfinder shows the middle square of the picture: keep that part.
  const side = Math.min(video.videoWidth, video.videoHeight);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = Math.min(side, 1800);
  canvas
    .getContext("2d")
    .drawImage(
      video,
      (video.videoWidth - side) / 2,
      (video.videoHeight - side) / 2,
      side,
      side,
      0,
      0,
      canvas.width,
      canvas.height,
    );
  $(".flash").classList.add("fire");
  const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.92));
  await sleep(reducedMotion ? 0 : 260);
  if (session !== state.camera) return; // cancelled while the photo was made
  closeCamera();
  scan({ blob });
}

// Examples

async function loadExamples() {
  const response = await fetch("/api/examples");
  const examples = response.ok ? await response.json() : [];
  if (!examples.length) return;
  const tilts = [-5, 3, -2, 4, -4, 2, -3, 5, -1, 3];
  $("#deck").replaceChildren(
    ...examples.map((example, i) => {
      const card = document.createElement("button");
      card.className = "polaroid";
      card.style.setProperty("--tilt", `${tilts[i % tilts.length]}deg`);
      card.style.setProperty("--i", i);
      card.innerHTML = `<img alt="" loading="lazy"><span></span>`;
      card.firstChild.src = example.image;
      card.lastChild.textContent = example.title;
      card.setAttribute("aria-label", `Try the example: ${example.title}`);
      card.addEventListener("click", () => {
        card.firstChild.style.viewTransitionName = "photo";
        scan({ example });
      });
      return card;
    }),
  );
  $("#credit-list").replaceChildren(
    ...examples.map((example) => {
      const item = document.createElement("li");
      const title = document.createElement("b");
      title.textContent = example.title;
      const source = document.createElement("a");
      source.href = example.source;
      source.target = "_blank";
      source.rel = "noopener";
      source.textContent = "source";
      item.append(title, ` by ${example.author}, ${example.license}, `, source);
      return item;
    }),
  );
  $("#examples").hidden = false;
  $("#open-credits").hidden = false;
}

// Small things

let toastTimer;
function toast(message) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => element.classList.remove("show"), 4500);
}

function wire() {
  $("#brand").addEventListener("click", home);
  $("#again").addEventListener("click", home);
  $("#cancel-scan").addEventListener("click", home);
  $("#open-camera").addEventListener("click", openCamera);
  $("#close-camera").addEventListener("click", closeCamera);
  $("#shutter").addEventListener("click", takePhoto);
  camera.addEventListener("close", closeCamera);
  $("#open-file").addEventListener("click", () => $("#file").click());
  $("#file").addEventListener("change", (event) => {
    scanFile(event.target.files[0]);
    event.target.value = "";
  });
  $("#next").addEventListener("click", () => {
    stop();
    next();
  });
  $("#back").addEventListener("click", back);
  $("#play").addEventListener("click", togglePlay);
  $("#rescan").addEventListener("click", () => scan(state.source, true));
  $("#notes").addEventListener("click", (event) => {
    state.notes = !state.notes;
    event.currentTarget.setAttribute("aria-pressed", state.notes);
    paint();
  });
  $("#card").addEventListener("click", (event) => {
    if (event.target.id === "fix") fixMistakes();
  });
  $("#thumb").addEventListener("click", () => $("#lightbox").showModal());
  $("#lightbox").addEventListener("click", () => $("#lightbox").close());
  $("#open-credits").addEventListener("click", () => $("#credits").showModal());
  numpad.addEventListener("click", (event) => {
    event.stopPropagation();
    const digit = event.target.dataset?.digit;
    if (digit !== undefined) edit(state.selected, digit === "0" ? "" : digit);
  });
  document.addEventListener("click", closeNumpad);
  addEventListener("resize", () => {
    closeNumpad();
    if (document.body.dataset.stage === "board") drawLinks(currentStep());
  });

  addEventListener("keydown", (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (document.body.dataset.stage !== "board" || document.querySelector("dialog[open]")) return;
    if (state.selected >= 0) {
      if (/^[1-9]$/.test(event.key)) edit(state.selected, event.key);
      else if (["Backspace", "Delete", "0"].includes(event.key)) edit(state.selected, "");
      else if (event.key === "Escape") closeNumpad();
      else return;
    } else if (["ArrowRight", " ", "Enter"].includes(event.key)) {
      if (event.target.closest?.("button") && event.key !== "ArrowRight") return;
      stop();
      next();
    } else if (event.key === "ArrowLeft") back();
    else if (event.key.toLowerCase() === "p") togglePlay();
    else if (event.key.toLowerCase() === "n") $("#notes").click();
    else return;
    event.preventDefault();
  });

  addEventListener("paste", (event) => {
    const file = [...(event.clipboardData?.files ?? [])].find((f) => f.type.startsWith("image/"));
    if (file) scanFile(file);
  });
  let depth = 0;
  const hasFiles = (event) => event.dataTransfer?.types.includes("Files");
  addEventListener("dragenter", (event) => {
    if (!hasFiles(event)) return;
    depth++;
    $("#drop").classList.add("over");
  });
  addEventListener("dragleave", (event) => {
    if (hasFiles(event) && --depth <= 0) $("#drop").classList.remove("over");
  });
  addEventListener("dragover", (event) => hasFiles(event) && event.preventDefault());
  addEventListener("drop", (event) => {
    if (!hasFiles(event)) return;
    event.preventDefault();
    depth = 0;
    $("#drop").classList.remove("over");
    scanFile([...event.dataTransfer.files].find((f) => f.type.startsWith("image/")));
  });
}

buildGrid();
wire();
loadExamples();
