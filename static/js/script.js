const $ = (id) => document.getElementById(id);
let current = null;               // summary now on screen
let activeTab = "short";
let source = { filename: "", file_type: "TEXT" };  // where the text came from

/* ---------- helpers ---------- */
async function api(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Cannot reach the server. Check that app.py is running.");
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong. Check the terminal.");
  return data;
}

// textContent is used everywhere, so notes can never run as HTML.
function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function showMessage(text) {
  $("message").textContent = text;
  $("message").hidden = !text;
}

async function run(task) {
  showMessage("");
  try {
    await task();
  } catch (err) {
    showMessage(err.message);
  }
}

/* ---------- navigation ---------- */
function navigate() {
  const names = ["dashboard", "summarise", "history", "about"];
  const name = names.includes(location.hash.slice(1)) ? location.hash.slice(1) : "dashboard";
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === name));
  document.querySelectorAll("nav a").forEach((a) => {
    if (a.hash === `#${name}`) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  window.scrollTo(0, 0);
  if (name === "dashboard") run(loadDashboard);
  if (name === "history") run(loadHistory);
}

/* ---------- lists ---------- */
function row(item) {
  const li = document.createElement("li");
  const info = element("span", "", "grow");
  const date = new Date(item.created_at.replace(" ", "T") + "Z").toLocaleString();
  info.append(element("b", item.filename), element("div", `${item.file_type}, ${item.word_count} words, ${date}`, "muted"));
  const open = element("button", "Open");
  open.onclick = () => run(async () => {
    const saved = await api(`/api/history/${item.id}`);
    $("text").value = saved.content;
    source = { filename: saved.filename, file_type: saved.file_type };
    $("file-name").textContent = `Loaded from history: ${saved.filename}`;
    updateCount();
    showResult(saved);
    location.hash = "summarise";
  });
  li.append(info, open);
  return li;
}

async function loadDashboard() {
  const data = await api("/api/dashboard");
  for (const key of ["documents", "words", "pdfs"]) $(`stat-${key}`).textContent = data.stats[key];
  $("engine-status").textContent = data.gemini ? "Gemini AI connected" : "Offline mode (no API key)";
  $("recent").replaceChildren(...(data.recent.length ? data.recent.map(row) : [element("li", "No summaries yet. Upload your first notes.")]));
}

async function loadHistory() {
  const items = await api(`/api/history?search=${encodeURIComponent($("search").value)}`);
  const rows = items.map((item) => {
    const li = row(item);
    const remove = element("button", "Delete");
    remove.onclick = () => run(async () => {
      if (!confirm(`Delete "${item.filename}"?`)) return;
      await api(`/api/history/${item.id}`, { method: "DELETE" });
      if (current && current.id === item.id) {
        current = null;
        $("output").hidden = true;
      }
      await loadHistory();
    });
    li.append(remove);
    return li;
  });
  $("history-list").replaceChildren(...(rows.length ? rows : [element("li", "No summaries found.")]));
}

/* ---------- result ---------- */
function showTab(tab) {
  activeTab = tab;
  const value = current.result[tab];
  if (Array.isArray(value)) {
    const list = document.createElement("ul");
    list.append(...value.map((point) => element("li", point)));
    $("summary").replaceChildren(list);
  } else {
    $("summary").textContent = value;
  }
  document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.tab === tab));
}

function showResult(data) {
  current = data;
  $("result-title").textContent = data.filename;
  $("meta").textContent = `Made with ${data.engine}`;
  $("original").textContent = data.content;
  $("keywords").replaceChildren(...data.result.keywords.map((k) => element("span", k)));
  $("download").href = `/api/history/${data.id}/download`;
  $("output").hidden = false;
  showTab("short");
}

/* ---------- input ---------- */
function updateCount() {
  $("count").textContent = `${$("text").value.trim().split(/\s+/).filter(Boolean).length} words`;
}

function resetSource() {
  source = { filename: "", file_type: "TEXT" };
  $("file-name").textContent = "No file chosen. You can also paste text below.";
}

function upload(file) {
  if (!file) return;
  run(async () => {
    const form = new FormData();
    form.append("file", file);
    $("file-name").textContent = `Reading ${file.name}...`;
    $("go").disabled = true;
    try {
      const data = await api("/api/upload", { method: "POST", body: form });
      $("text").value = data.text;
      source = { filename: data.filename, file_type: data.file_type };
      $("file-name").textContent = `Loaded: ${data.filename}`;
      updateCount();
    } catch (err) {
      $("text").value = "";
      resetSource();
      updateCount();
      throw err;
    } finally {
      $("go").disabled = false;
      $("file").value = "";
    }
  });
}

$("file").onchange = () => upload($("file").files[0]);
["dragover", "dragenter"].forEach((name) => $("drop").addEventListener(name, (e) => {
  e.preventDefault();
  $("drop").classList.add("over");
}));
$("drop").addEventListener("dragleave", () => $("drop").classList.remove("over"));
$("drop").addEventListener("drop", (e) => {
  e.preventDefault();
  $("drop").classList.remove("over");
  upload(e.dataTransfer.files[0]);
});

$("text").oninput = () => {
  if (!$("text").value.trim()) resetSource();
  updateCount();
};

$("clear").onclick = () => {
  $("text").value = "";
  $("output").hidden = true;
  current = null;
  resetSource();
  updateCount();
  showMessage("");
};

$("go").onclick = () => run(async () => {
  $("go").disabled = true;
  $("go").textContent = "Summarising...";
  try {
    const data = await api("/api/summarize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: $("text").value, mode: $("mode").value, ...source }),
    });
    showResult(data);
    if (data.warning) showMessage(data.warning);
    $("output").scrollIntoView({ behavior: "smooth" });
    const dash = await api("/api/dashboard");
    $("engine-status").textContent = dash.gemini ? "Gemini AI connected" : "Offline mode (no API key)";
  } finally {
    $("go").disabled = false;
    $("go").textContent = "Summarise";
  }
});

document.querySelectorAll(".tabs button").forEach((b) => (b.onclick = () => showTab(b.dataset.tab)));

$("copy").onclick = () => run(async () => {
  const value = current.result[activeTab];
  await navigator.clipboard.writeText(Array.isArray(value) ? value.map((p) => `- ${p}`).join("\n") : value);
  $("copy").textContent = "Copied";
  setTimeout(() => ($("copy").textContent = "Copy"), 1500);
});

$("search").oninput = () => run(loadHistory);
window.addEventListener("hashchange", navigate);
navigate();
run(async () => {
  const data = await api("/api/dashboard");
  $("engine-status").textContent = data.gemini ? "Gemini AI connected" : "Offline mode (no API key)";
});
