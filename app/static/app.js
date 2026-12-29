// LANWarden UI behaviour: nav/chips/FAB chrome, the scan-now control, and the
// small motions (status shimmer, confirm strike-through-and-glide) called for
// by the design spec. Everything here respects prefers-reduced-motion.

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const WORKING_WORDS = ["Thinking", "Tinkering", "Putting the pieces together", "Connecting the dots"];

function toast(text) {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = text;
  el.classList.add("show");
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove("show"), 2600);
}

/* ---------- chip rows: horizontal scroll + overflow arrows ---------- */
function initChipRow(wrap) {
  const row = wrap.querySelector(".chip-row");
  const left = wrap.querySelector(".chip-arrow.left");
  const right = wrap.querySelector(".chip-arrow.right");
  if (!row) return;
  function update() {
    const overflow = row.scrollWidth > row.clientWidth + 4;
    if (left) left.classList.toggle("hidden", !overflow || row.scrollLeft <= 4);
    if (right) right.classList.toggle("hidden", !overflow || row.scrollLeft >= row.scrollWidth - row.clientWidth - 4);
  }
  left && left.addEventListener("click", () => row.scrollBy({ left: -160, behavior: reduceMotion ? "auto" : "smooth" }));
  right && right.addEventListener("click", () => row.scrollBy({ left: 160, behavior: reduceMotion ? "auto" : "smooth" }));
  row.addEventListener("scroll", update);
  window.addEventListener("resize", update);
  update();
}
document.querySelectorAll(".chip-row-wrap").forEach(initChipRow);

/* ---------- generic chip filtering (data-filter-target + data-category rows) ---------- */
document.querySelectorAll("[data-filter-chips]").forEach((wrap) => {
  const targetSel = wrap.dataset.filterChips;
  wrap.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      wrap.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      const value = chip.dataset.value || "";
      document.querySelectorAll(targetSel).forEach((row) => {
        const show = !value || row.dataset.category === value || (value === "online" && row.dataset.online === "1")
          || (value === "blocked" && row.dataset.blocked === "1");
        row.classList.toggle("hidden", !show);
      });
    });
  });
});

/* ---------- floating + add button ---------- */
const fabBtn = document.getElementById("fabBtn");
const fabMenu = document.getElementById("fabMenu");
if (fabBtn && fabMenu) {
  fabBtn.addEventListener("click", () => {
    fabBtn.classList.toggle("open");
    fabMenu.classList.toggle("open");
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".fab-wrap")) {
      fabBtn.classList.remove("open");
      fabMenu.classList.remove("open");
    }
  });
}

/* ---------- expandable one-line "response" cards ---------- */
document.addEventListener("click", (e) => {
  const card = e.target.closest("[data-expand]");
  if (!card || e.target.closest("a, button, .confirm-btn")) return;
  const detail = document.getElementById(card.dataset.expand);
  if (!detail) return;
  const open = detail.classList.toggle("open");
  card.setAttribute("aria-expanded", open ? "true" : "false");
});

/* ---------- scan now (shared by dashboard + device page) ---------- */
function startWorkingCard(container, label) {
  container.innerHTML = `
    <div class="resp-card" style="cursor:default">
      <span class="resp-icon">🛰️</span>
      <div class="resp-main">
        <div class="resp-name">${label}</div>
        <div class="shimmer-track"></div>
      </div>
      <span class="status-words" data-words></span>
    </div>`;
  const wordsEl = container.querySelector("[data-words]");
  let i = 0;
  wordsEl.textContent = WORKING_WORDS[0];
  const timer = reduceMotion ? null : setInterval(() => {
    i = (i + 1) % WORKING_WORDS.length;
    wordsEl.textContent = WORKING_WORDS[i];
  }, 1100);
  return () => clearInterval(timer);
}

function runScan(onDone) {
  const scanStatusEl = document.getElementById("scanStatus");
  if (!scanStatusEl) return;
  scanStatusEl.classList.remove("hidden");
  const stop = startWorkingCard(scanStatusEl, "Scanning your network");
  fetch("/scan/run", { method: "POST" })
    .then(() => poll())
    .catch(() => { stop(); scanStatusEl.classList.add("hidden"); toast("Could not start the scan."); });

  function poll() {
    fetch("/scan/status").then((r) => r.json()).then((s) => {
      if (s.running) { setTimeout(poll, 1200); return; }
      stop();
      scanStatusEl.classList.add("hidden");
      toast(s.last_error ? "Scan finished with an error." : "Scan complete.");
      if (onDone) onDone();
    });
  }
}

document.querySelectorAll("[data-action='scan']").forEach((btn) => {
  btn.addEventListener("click", () => {
    fabBtn && fabBtn.classList.remove("open");
    fabMenu && fabMenu.classList.remove("open");
    runScan(() => window.dashboardRefresh && window.dashboardRefresh());
  });
});

/* ---------- confirm: strike through, then glide into the confirmed list ---------- */
document.addEventListener("click", (e) => {
  const btn = e.target.closest(".confirm-btn");
  if (!btn) return;
  e.preventDefault();
  e.stopPropagation();
  const row = btn.closest(".resp-card");
  const mac = row.dataset.mac;
  const target = document.getElementById("allDevices");
  fetch(`/device/${mac}/confirm`, { method: "POST" }).then(() => {
    const nameEl = row.querySelector(".resp-name");
    nameEl.classList.add("done");
    btn.remove();
    const badge = row.querySelector(".badge.pending");
    if (badge) badge.remove();
    const settle = reduceMotion ? 80 : 420;
    setTimeout(() => {
      row.classList.add("leaving");
      setTimeout(() => {
        row.remove();
        const reviewList = document.getElementById("needsReview");
        if (reviewList && !reviewList.querySelector(".resp-card")) {
          const section = document.getElementById("needsReviewCard");
          if (section) section.classList.add("hidden");
        }
        if (target) {
          nameEl.classList.remove("done");
          row.classList.remove("leaving");
          row.classList.add("entering");
          target.prepend(row);
          requestAnimationFrame(() => row.classList.remove("entering"));
        }
      }, reduceMotion ? 0 : 260);
    }, settle);
  });
});

/* ---------- toolbox: run a tool, show a one-line result card ---------- */
const TOOL_META = {
  ping: { icon: "📶", label: "Ping" },
  scan: { icon: "🔎", label: "Port scan" },
  traceroute: { icon: "🧭", label: "Traceroute" },
  wake: { icon: "⏰", label: "Wake on LAN" },
};

document.querySelectorAll("[data-tool]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const mac = btn.dataset.mac;
    const name = btn.dataset.tool;
    const meta = TOOL_META[name];
    const list = document.getElementById("toolResults");
    const id = `tool-${name}-${Date.now()}`;
    const card = document.createElement("div");
    card.className = "resp-card entering";
    card.innerHTML = `
      <span class="resp-icon">${meta.icon}</span>
      <div class="resp-main">
        <div class="resp-name">${meta.label}</div>
        <div class="shimmer-track"></div>
      </div>
      <span class="status-words" data-words></span>`;
    list.prepend(card);
    requestAnimationFrame(() => card.classList.remove("entering"));
    const wordsEl = card.querySelector("[data-words]");
    let i = 0;
    wordsEl.textContent = WORKING_WORDS[0];
    const timer = reduceMotion ? null : setInterval(() => {
      i = (i + 1) % WORKING_WORDS.length;
      wordsEl.textContent = WORKING_WORDS[i];
    }, 1100);

    fetch(`/device/${mac}/tool/${name}`, { method: "POST" })
      .then((r) => r.json())
      .then((data) => {
        clearInterval(timer);
        const preview = summarize(name, data);
        const full = fullText(name, data);
        card.innerHTML = `
          <span class="resp-icon">${meta.icon}</span>
          <div class="resp-main">
            <div class="resp-name">${meta.label}</div>
            <div class="resp-preview">${preview}</div>
          </div>
          <span class="chevron">&rsaquo;</span>`;
        card.dataset.expand = id;
        card.setAttribute("aria-expanded", "false");
        const detail = document.createElement("div");
        detail.className = "resp-detail";
        detail.id = id;
        detail.innerHTML = `<div class="mono-out">${full}</div>`;
        card.after(detail);
      })
      .catch(() => {
        clearInterval(timer);
        card.querySelector(".resp-main").innerHTML =
          `<div class="resp-name">${meta.label}</div><div class="resp-preview">Could not run this tool.</div>`;
      });
  });
});

function esc(s) {
  return String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}
function summarize(name, data) {
  if (name === "ping") {
    const m = (data.output || "").match(/(\d+) received/);
    return data.ok ? `${m ? m[1] : "some"} replies received` : "No replies - device may be offline";
  }
  if (name === "scan") return `${(data.ports || []).length} open port(s) found`;
  if (name === "traceroute") return "Tap to see the full route";
  if (name === "wake") return "Magic packet sent";
  return "Done";
}
function fullText(name, data) {
  if (name === "scan") {
    return (data.ports || []).map((p) => esc(`${p.port}/tcp - ${p.service}`)).join("\n") || "No open ports found.";
  }
  return esc(data.output || JSON.stringify(data));
}
