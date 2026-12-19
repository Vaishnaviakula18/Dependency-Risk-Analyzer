# 🛡️ Dependency Risk Analyzer

A web tool that checks a Python project for **known security vulnerabilities in its dependencies**. Upload your project as a ZIP, and the app finds `requirements.txt`, looks up every pinned package in the [OSV.dev](https://osv.dev) vulnerability database, and shows a colour-coded risk report.

## ✨ Features

- 📦 **Upload a ZIP**: the app finds `requirements.txt` automatically, even inside a project folder
- 🔎 **Live vulnerability lookup** using the free [OSV.dev](https://osv.dev) API (no API key needed)
- 🚦 **Clear risk levels**: SAFE, LOW, MEDIUM, HIGH or UNKNOWN for every package
- 🎯 **Counts High and Critical issues** (CVSS score 7.0 or higher) separately from the total
- 🔗 **Links to the full advisory** on osv.dev for each vulnerability found
- ⚡ **Fast**: several packages are checked at the same time
- 🧾 **Honest reporting**: lookups that fail show as UNKNOWN (never as "safe"), and lines it can't check are listed
- 🔒 **Safe handling of uploads**: nothing from the ZIP is extracted to disk

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, Requests
- **Frontend:** HTML, CSS, vanilla JavaScript
- **Data source:** [OSV.dev](https://osv.dev) vulnerability database

## ⚙️ How It Works

```
 Browser (index.html)                    FastAPI backend                      OSV.dev
 ───────────────────                     ───────────────                      ───────
 1. Upload project.zip  ──────────────►  2. Find requirements.txt
                                         3. Parse pinned packages (name==version)
                                         4. Ask OSV about each package  ─────►  known vulnerabilities
                                         5. Score severity, assign risk level ◄─────
 6. Show colour-coded table  ◄──────────  JSON report
```

### Risk levels

| Level | Meaning |
|---|---|
| 🟢 **SAFE** | No known vulnerabilities |
| 🟡 **LOW** | Known vulnerabilities, but none rated High or Critical |
| 🟠 **MEDIUM** | 1 or 2 High/Critical vulnerabilities |
| 🔴 **HIGH** | 3 or more High/Critical vulnerabilities |
| ⚪ **UNKNOWN** | The lookup failed (network problem or rate limit). Try again. |

## 📁 Project Structure

```
risk-analyzer/
├── backend/
│   ├── main.py                       # FastAPI app and the /analyze endpoint
│   ├── requirements.txt              # Backend dependencies
│   ├── analyzers/
│   │   ├── vulnerability_checker.py  # OSV.dev lookup and CVSS severity scoring
│   │   └── dependency_graph.py       # Builds the per-package risk report
│   ├── parsers/
│   │   └── requirements_parser.py    # Reads requirements.txt lines
│   └── utils/
│       └── file_utils.py             # Finds requirements.txt inside the ZIP
├── frontend/
│   ├── index.html                    # Upload page and results table
│   └── script.js                     # Calls the API and renders the report
├── .gitignore
└── README.md
```

## ✅ Requirements

- Python 3.9 or newer. Check with `python3 --version`
- An internet connection (the app queries `api.osv.dev`)
- Any modern web browser

## 🚀 How to Run

You need **two terminal windows**: one for the backend and one for the frontend.

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/risk-analyzer.git
cd risk-analyzer
```

### 2. Start the backend (Terminal 1)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
cd backend
uvicorn main:app --reload
```

> On Windows, activate the environment with `venv\Scripts\activate` instead.

You should see `Uvicorn running on http://127.0.0.1:8000`. Leave this terminal open. You can also try the interactive API docs at **http://127.0.0.1:8000/docs**.

> ⚠️ Run `uvicorn` from inside the `backend` folder. Running it from the project root gives `ModuleNotFoundError`.

### 3. Open the frontend (Terminal 2 or just your browser)

The simplest way is to open `frontend/index.html` in your browser by double-clicking it.

Or serve it with Python:

```bash
cd frontend
python3 -m http.server 5500
```

Then open **http://localhost:5500**.

### 4. Analyze a project

1. Click **Choose File** and select a project ZIP that contains a `requirements.txt`.
2. Click **Analyze**.
3. The report appears in a table with a summary at the top.

### Try it with a demo project

Create a small project with old package versions that have known vulnerabilities:

```bash
mkdir demo
printf "flask==0.12\nrequests==2.19.0\njinja2==2.10\n" > demo/requirements.txt
zip -r demo.zip demo
```

Upload `demo.zip`. On Windows, create the folder and file by hand, then right-click the folder and choose **Send to → Compressed (zipped) folder**.

## 🔌 API

**POST** `http://127.0.0.1:8000/analyze`, with a ZIP file in the form field `file`.

Example response (illustrative values):

```json
{
  "requirements_file": "demo/requirements.txt",
  "total_dependencies": 3,
  "summary": { "HIGH": 1, "MEDIUM": 1, "LOW": 1 },
  "skipped": [
    { "line": "Django>=3.2", "reason": "version not pinned with ==" }
  ],
  "analysis": [
    {
      "name": "flask",
      "version": "0.12",
      "risk_level": "HIGH",
      "high_or_critical_vulnerabilities": 4,
      "total_vulnerabilities": 6,
      "vulnerability_ids": ["GHSA-xxxx-xxxx-xxxx", "PYSEC-xxxx-xx"]
    }
  ]
}
```

Errors return a JSON body such as `{ "detail": "requirements.txt not found in the ZIP" }` with status `400`, `404` or `413`.

| Status | Reason |
|---|---|
| 400 | Not a `.zip`, a corrupt ZIP, or more than 200 pinned packages |
| 404 | No `requirements.txt` in the ZIP |
| 413 | ZIP larger than 20 MB |

## ⚠️ Limitations

- **Only exactly pinned packages are checked** (for example `flask==2.0.1`). Lines like `flask>=2.0` have no single version to look up, so they are listed as "skipped" in the report.
- **Direct dependencies only.** Packages that your packages depend on (transitive dependencies) are not analyzed.
- **Severity comes from the advisory data.** Advisories rated only with the newer CVSS v4 and no other rating are counted in the total but not as High or Critical.
- Results are only as complete as the OSV.dev database. This tool is a learning project and a quick check, not a replacement for tools like `pip-audit` or Dependabot.

## 🧩 Troubleshooting

**`ModuleNotFoundError: No module named 'analyzers'`**
Start the server from inside the `backend` folder: `cd backend`, then `uvicorn main:app --reload`.

**"Backend not reachable" in the browser**
Make sure the backend terminal is running on port 8000.

**`Address already in use`**
Another program is using port 8000. Start on another port with `uvicorn main:app --reload --port 8001`, and change `API_URL` at the top of `frontend/script.js` to match.

**Many packages show UNKNOWN**
The lookup to OSV.dev failed. Check your internet connection, wait a moment and analyze again.

**"requirements.txt not found in the ZIP"**
The ZIP must contain a file named exactly `requirements.txt`. Copies inside `venv`, `node_modules` and `__MACOSX` folders are ignored.

## 🔮 Future Improvements

- Analyze transitive dependencies
- Support `pyproject.toml`, `Pipfile` and `package.json`
- Suggest the nearest safe version to upgrade to
- Export the report as PDF or CSV
- Docker setup
