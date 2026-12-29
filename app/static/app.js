// LANWarden UI behaviour: nav/chips/FAB chrome, the scan-now control, and the
// small motions (status shimmer, confirm strike-through-and-glide) called for
// by the design spec. Everything here respects prefers-reduced-motion.

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const WORKING_WORDS = ["Thinking", "Tinkering", "Putting the pieces together", "Connecting the dots"];

/* ---------- a few stroke icons, mirroring icons.py, for markup app.js builds itself ---------- */
function svgIcon(body, size) {
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`;
}
const ICON_PATHS = {
  radar: '<path d="M12 12 20 8"/><path d="M12 12V3"/><path d="M12 12a9 9 0 1 0 9-9"/><path d="M12 12a5 5 0 1 0 5-5"/><circle cx="19" cy="5" r="1.3" fill="currentColor" stroke="none"/>',
  wifi: '<path d="M2 8.8a16 16 0 0 1 20 0"/><path d="M5.3 12.6a11.3 11.3 0 0 1 13.4 0"/><path d="M8.6 16.3a6.6 6.6 0 0 1 6.8 0"/><path d="M12 20h.01"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.3-4.3"/>',
  route: '<circle cx="6" cy="18" r="2.2"/><circle cx="18" cy="6" r="2.2"/><path d="M8 18h7a3 3 0 0 0 3-3v-1a3 3 0 0 0-3-3H9a3 3 0 0 1-3-3V7"/>',
  alarm: '<circle cx="12" cy="13.5" r="7.2"/><path d="M12 9.5V13l2.4 1.4"/><path d="m5 4 2.5 2"/><path d="m19 4-2.5 2"/><path d="M8 2.2h8"/>',
  "chevron-right": '<path d="m9 6 6 6-6 6"/>',
};
function icon(name, size) {
  return svgIcon(ICON_PATHS[name] || "", size || 16);
}

/* ---------- night mode toggle (persisted, applied before paint by an inline head script) ---------- */
(function () {
  const btn = document.getElementById("themeToggle");
  if (!btn) return;
  btn.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "night" ? "light" : "night";
    if (next === "night") document.documentElement.setAttribute("data-theme", "night");
    else document.documentElement.removeAttribute("data-theme");
    try { localStorage.setItem("lanwarden-theme", next); } catch (e) {}
  });
})();

/* ---------- sky reacts a little to the cursor (skipped on touch / reduced motion) ---------- */
if (!reduceMotion && window.matchMedia("(hover: hover)").matches) {
  let raf = null;
  window.addEventListener("mousemove", (e) => {
    if (raf) return;
    raf = requestAnimationFrame(() => {
      raf = null;
      const x = (e.clientX / window.innerWidth - 0.5) * 2;
      const y = (e.clientY / window.innerHeight - 0.5) * 2;
      document.documentElement.style.setProperty("--parallax-x", (x * -14).toFixed(1) + "px");
      document.documentElement.style.setProperty("--parallax-y", (y * -8).toFixed(1) + "px");
    });
  });
}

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
      <span class="resp-icon" style="--accent: var(--blue)">${icon("radar", 20)}</span>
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
  ping: { icon: "wifi", label: "Ping" },
  scan: { icon: "search", label: "Port scan" },
  traceroute: { icon: "route", label: "Traceroute" },
  wake: { icon: "alarm", label: "Wake on LAN" },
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
      <span class="resp-icon" style="--accent: var(--blue)">${icon(meta.icon, 20)}</span>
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
          <span class="resp-icon" style="--accent: var(--blue)">${icon(meta.icon, 20)}</span>
          <div class="resp-main">
            <div class="resp-name">${meta.label}</div>
            <div class="resp-preview">${preview}</div>
          </div>
          <span class="chevron">${icon("chevron-right", 16)}</span>`;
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
