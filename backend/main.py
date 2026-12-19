import zipfile
from collections import Counter

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from analyzers.dependency_graph import build_dependency_report
from analyzers.vulnerability_checker import check_vulnerability
from parsers.requirements_parser import parse_requirements
from utils.file_utils import find_requirements_in_zip

MAX_UPLOAD_MB = 20
MAX_DEPENDENCIES = 200

app = FastAPI(title="Dependency Risk Analyzer")

# Open CORS is fine for a local tool. Restrict allow_origins if you ever deploy this.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"status": "Dependency Risk Analyzer backend running"}


# A plain `def` (not `async def`): FastAPI runs it in a worker thread, so the
# blocking network calls to OSV.dev don't freeze the server.
@app.post("/analyze")
def analyze_project(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Please upload a .zip file")

    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)
    if size > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"ZIP is too large (max {MAX_UPLOAD_MB} MB)")

    try:
        found = find_requirements_in_zip(file.file)
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="That file is not a valid ZIP archive")
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    if found is None:
        raise HTTPException(status_code=404, detail="requirements.txt not found in the ZIP")

    requirements_path, text = found
    dependencies, skipped = parse_requirements(text)

    if len(dependencies) > MAX_DEPENDENCIES:
        raise HTTPException(
            status_code=400,
            detail=f"Too many pinned dependencies (max {MAX_DEPENDENCIES})",
        )

    analysis = build_dependency_report(dependencies, check_vulnerability)
    summary = Counter(row["risk_level"] for row in analysis)

    return {
        "requirements_file": requirements_path,
        "total_dependencies": len(dependencies),
        "summary": dict(summary),
        "skipped": skipped,
        "analysis": analysis,
    }
