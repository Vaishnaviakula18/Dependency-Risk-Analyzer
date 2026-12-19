// Backend address (start it with: uvicorn main:app --reload)
const API_URL = "http://127.0.0.1:8000";

const RISK_LEVELS = ["HIGH", "MEDIUM", "LOW", "SAFE", "UNKNOWN"];

function setMessage(text, isError = false) {
  const box = document.getElementById("message");
  box.textContent = text;
  box.className = isError ? "error" : "";
}

// Build elements with textContent (never innerHTML) so a package name
// in an uploaded file can't inject HTML or scripts into the page.
function makeCell(text, className) {
  const td = document.createElement("td");
  td.textContent = text;
  if (className) td.className = className;
  return td;
}

function renderSummary(summary) {
  const box = document.getElementById("summary");
  box.textContent = "";
  RISK_LEVELS.forEach((level) => {
    if (!summary[level]) return;
    const badge = document.createElement("span");
    badge.className = `badge ${level}`;
    badge.textContent = `${level}: ${summary[level]}`;
    box.appendChild(badge);
  });
}

function renderTable(rows) {
  const table = document.getElementById("resultTable");
  const tbody = table.querySelector("tbody");
  tbody.textContent = "";

  rows.forEach((dep) => {
    const row = document.createElement("tr");
    row.className = dep.risk_level;

    row.appendChild(makeCell(dep.name));
    row.appendChild(makeCell(dep.version));
    row.appendChild(makeCell(dep.risk_level));
    row.appendChild(makeCell(dep.high_or_critical_vulnerabilities ?? "-"));
    row.appendChild(makeCell(dep.total_vulnerabilities ?? "-"));

    const ids = makeCell("", "ids");
    if (dep.error) {
      ids.textContent = dep.error;
    } else {
      (dep.vulnerability_ids || []).forEach((id) => {
        const link = document.createElement("a");
        link.href = `https://osv.dev/vulnerability/${encodeURIComponent(id)}`;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = id;
        ids.appendChild(link);
      });
    }
    row.appendChild(ids);
    tbody.appendChild(row);
  });

  table.hidden = rows.length === 0;
}

function renderSkipped(skipped) {
  const box = document.getElementById("skipped");
  box.textContent = "";
  if (!skipped.length) return;
  box.textContent =
    `${skipped.length} line(s) could not be checked: ` +
    skipped.map((s) => `${s.line} (${s.reason})`).join("; ");
}

async function analyze() {
  const file = document.getElementById("fileInput").files[0];
  const button = document.getElementById("analyzeBtn");

  if (!file) {
    setMessage("Please choose a ZIP file first.", true);
    return;
  }

  const formData = new FormData();
  formData.append("file", file);

  button.disabled = true;
  setMessage("Analyzing… this can take a few seconds.");

  try {
    const response = await fetch(`${API_URL}/analyze`, { method: "POST", body: formData });
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Something went wrong.");
    }

    renderSummary(data.summary);
    renderTable(data.analysis);
    renderSkipped(data.skipped);
    setMessage(`Checked ${data.total_dependencies} package(s) from ${data.requirements_file}`);
  } catch (error) {
    renderSummary({});
    renderTable([]);
    renderSkipped([]);
    const backendDown = error instanceof TypeError;
    setMessage(
      backendDown ? "Backend not reachable. Is the server running on port 8000?" : error.message,
      true
    );
  } finally {
    button.disabled = false;
  }
}
