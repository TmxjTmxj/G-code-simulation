const canvas = document.getElementById("toolpathCanvas");
const ctx = canvas.getContext("2d");
const progressEl = document.getElementById("timelineProgress");
const playButton = document.getElementById("playButton");
const simulateButton = document.getElementById("simulateButton");
const toast = document.getElementById("toast");
const lineReadout = document.getElementById("lineReadout");
const positionReadout = document.getElementById("positionReadout");
const cycleTime = document.getElementById("cycleTime");
const spindleInput = document.getElementById("spindleInput");
const feedInput = document.getElementById("feedInput");
const spindleReadout = document.getElementById("spindleReadout");
const feedReadout = document.getElementById("feedReadout");
const planeReadout = document.getElementById("planeReadout");
const depthInput = document.getElementById("depthInput");
const depthReadout = document.getElementById("depthReadout");
const safeHeightInput = document.getElementById("safeHeightInput");
const safeHeightReadout = document.getElementById("safeHeightReadout");

let progress = 0;
let playing = false;
let timer = null;

const programSteps = [
  { line: "N001", x: 0, z: 5 },
  { line: "N002", x: 0, z: 5 },
  { line: "N003", x: 0, z: 5 },
  { line: "N004", x: 0, z: 5 },
  { line: "N005", x: 0, z: 0 },
  { line: "N006", x: 80, z: 0 },
  { line: "N007", x: 80, z: -40 },
  { line: "N008", x: 20, z: -60 },
  { line: "N009", x: 0, z: -40 },
  { line: "N010", x: 0, z: 5 },
  { line: "N011", x: 0, z: 5 },
];

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("is-visible");
  window.clearTimeout(showToast.hideTimer);
  showToast.hideTimer = window.setTimeout(() => {
    toast.classList.remove("is-visible");
  }, 1800);
}

function fitCanvas() {
  const rect = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.max(640, Math.floor(rect.width * ratio));
  canvas.height = Math.max(360, Math.floor(rect.height * ratio));
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
  drawToolpath();
}

function mapPoint(x, z) {
  const rect = canvas.getBoundingClientRect();
  const pad = 72;
  const maxX = 90;
  const minZ = -70;
  const maxZ = 12;
  return {
    x: pad + (x / maxX) * (rect.width - pad * 2),
    y: pad + ((maxZ - z) / (maxZ - minZ)) * (rect.height - pad * 2),
  };
}

function drawGrid() {
  const rect = canvas.getBoundingClientRect();
  ctx.clearRect(0, 0, rect.width, rect.height);
  ctx.save();
  ctx.strokeStyle = "#d7dee8";
  ctx.lineWidth = 1;
  for (let x = 72; x < rect.width - 40; x += 48) {
    ctx.beginPath();
    ctx.moveTo(x, 38);
    ctx.lineTo(x, rect.height - 48);
    ctx.stroke();
  }
  for (let y = 48; y < rect.height - 44; y += 42) {
    ctx.beginPath();
    ctx.moveTo(42, y);
    ctx.lineTo(rect.width - 42, y);
    ctx.stroke();
  }
  const zero = mapPoint(0, 0);
  ctx.strokeStyle = "#344054";
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(42, zero.y);
  ctx.lineTo(rect.width - 42, zero.y);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(zero.x, 38);
  ctx.lineTo(zero.x, rect.height - 48);
  ctx.stroke();
  ctx.fillStyle = "#667085";
  ctx.font = "12px Cascadia Mono, monospace";
  ctx.fillText("X / mm", rect.width - 96, zero.y - 10);
  ctx.fillText("Z / mm", zero.x + 10, 52);
  ctx.restore();
}

function drawPolyline(points, color, dashed = false, width = 3) {
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  if (dashed) ctx.setLineDash([8, 8]);
  ctx.beginPath();
  points.forEach((point, index) => {
    const mapped = mapPoint(point.x, point.z);
    if (index === 0) ctx.moveTo(mapped.x, mapped.y);
    else ctx.lineTo(mapped.x, mapped.y);
  });
  ctx.stroke();
  ctx.restore();
}

function drawArc() {
  const p1 = mapPoint(80, 0);
  const p2 = mapPoint(80, -40);
  const center = mapPoint(58, -20);
  ctx.save();
  ctx.strokeStyle = "#f79009";
  ctx.lineWidth = 3.2;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(p1.x, p1.y);
  ctx.quadraticCurveTo(center.x + 62, center.y, p2.x, p2.y);
  ctx.stroke();
  ctx.restore();
}

function drawMarkers() {
  const start = mapPoint(0, 0);
  const end = mapPoint(0, 5);
  const currentStep = programSteps[Math.min(programSteps.length - 1, Math.floor(progress * (programSteps.length - 1)))];
  const current = mapPoint(currentStep.x, currentStep.z);

  [
    { point: start, color: "#168a4a", label: "START" },
    { point: end, color: "#c73535", label: "END" },
    { point: current, color: "#155eef", label: "TOOL" },
  ].forEach((marker) => {
    ctx.save();
    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = marker.color;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(marker.point.x, marker.point.y, marker.label === "TOOL" ? 8 : 6, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = marker.color;
    ctx.font = "11px Cascadia Mono, monospace";
    ctx.fillText(marker.label, marker.point.x + 10, marker.point.y - 8);
    ctx.restore();
  });
}

function drawBounds() {
  const a = mapPoint(0, 5);
  const b = mapPoint(84, -64);
  ctx.save();
  ctx.strokeStyle = "#98a2b3";
  ctx.setLineDash([6, 6]);
  ctx.strokeRect(a.x, a.y, b.x - a.x, b.y - a.y);
  ctx.fillStyle = "#667085";
  ctx.font = "11px Cascadia Mono, monospace";
  ctx.fillText("DXF BOUNDS X0~84 Z-64~5", a.x + 8, a.y + 18);
  ctx.restore();
}

function drawToolpath() {
  drawGrid();
  drawBounds();
  drawPolyline(
    [
      { x: 0, z: 5 },
      { x: 0, z: 0 },
    ],
    "#667085",
    true,
    2.4
  );
  drawPolyline(
    [
      { x: 0, z: 0 },
      { x: 80, z: 0 },
    ],
    "#155eef"
  );
  drawArc();
  drawPolyline(
    [
      { x: 80, z: -40 },
      { x: 20, z: -60 },
      { x: 0, z: -40 },
    ],
    "#155eef"
  );
  drawPolyline(
    [
      { x: 0, z: -40 },
      { x: 0, z: 5 },
    ],
    "#667085",
    true,
    2.4
  );
  drawMarkers();
}

function updatePlayback() {
  progressEl.style.width = `${Math.round(progress * 100)}%`;
  const index = Math.min(programSteps.length - 1, Math.floor(progress * (programSteps.length - 1)));
  const step = programSteps[index];
  lineReadout.textContent = `当前行 ${step.line}`;
  positionReadout.textContent = `X${step.x.toFixed(3)} Z${step.z.toFixed(3)}`;
  cycleTime.textContent = `00:${String(Math.floor(progress * 18)).padStart(2, "0")}.${Math.floor((progress * 10) % 10)}`;
  drawToolpath();
}

function togglePlayback() {
  playing = !playing;
  showToast(playing ? "仿真播放中" : "仿真已暂停");
  if (playing) {
    timer = window.setInterval(() => {
      progress += 0.018;
      if (progress >= 1) {
        progress = 1;
        playing = false;
        window.clearInterval(timer);
        showToast("仿真完成，发现 2 条建议复核项");
      }
      updatePlayback();
    }, 120);
  } else {
    window.clearInterval(timer);
  }
}

document.querySelectorAll("[data-toast]").forEach((button) => {
  button.addEventListener("click", () => showToast(button.dataset.toast));
});

document.querySelectorAll(".segmented button").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".segmented button").forEach((item) => item.classList.remove("is-active"));
    button.classList.add("is-active");
    planeReadout.textContent = button.dataset.mode === "lathe" ? "G18 XZ" : "G17 XY";
    showToast(`${button.textContent} 已应用`);
  });
});

document.querySelectorAll(".nav-item").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach((item) => item.classList.remove("is-active"));
    button.classList.add("is-active");
    showToast(`${button.textContent.trim()} 已选中`);
  });
});

document.querySelectorAll(".tool-button").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".tool-button").forEach((item) => item.classList.remove("is-active"));
    button.classList.add("is-active");
    showToast(`画布工具：${button.textContent}`);
  });
});

spindleInput.addEventListener("input", () => {
  spindleReadout.textContent = `${spindleInput.value} rpm`;
});

feedInput.addEventListener("input", () => {
  feedReadout.textContent = `${feedInput.value} mm/min`;
});

depthInput.addEventListener("input", () => {
  depthReadout.textContent = `${Number(depthInput.value).toFixed(1)} mm`;
});

safeHeightInput.addEventListener("input", () => {
  safeHeightReadout.textContent = `${Number(safeHeightInput.value).toFixed(1)} mm`;
});

playButton.addEventListener("click", togglePlayback);
simulateButton.addEventListener("click", () => {
  progress = 0;
  updatePlayback();
  if (!playing) togglePlayback();
});

window.addEventListener("resize", fitCanvas);
fitCanvas();
updatePlayback();
