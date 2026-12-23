"""Local-only studio server. Run from repository root."""
import json
import sys
import uuid
import shutil
import subprocess
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel

ROOT=Path(__file__).resolve().parents[1]
JOBS=ROOT/"studio_jobs"
JOBS.mkdir(exist_ok=True)
app=FastAPI()
UPLOADS=ROOT/"studio_uploads"
UPLOADS.mkdir(exist_ok=True)

@app.post("/uploads")
def upload(file:UploadFile=File(...)):
    suffix=Path(file.filename or "").suffix.lower()
    if suffix not in {".mp4",".mov",".mkv",".webm"}: raise HTTPException(400,"Unsupported video")
    path=UPLOADS/(uuid.uuid4().hex+suffix)
    size=0
    try:
        with path.open("xb") as out:
            while chunk:=file.file.read(1024*1024):
                size+=len(chunk)
                if size>2*1024**3: raise HTTPException(413,"Video exceeds 2 GiB")
                out.write(chunk)
        from engine.media import inspect
        inspect(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {"source":str(path)}

class EditRequest(BaseModel):
    source: str
    reference_dir: str
    instructions: str=""
    broll_dir: str|None=None

@app.get("/")
def index():
    return FileResponse(ROOT/"studio"/"index.html")

@app.post("/jobs")
def create(req:EditRequest):
    if not Path(req.source).is_file() or not Path(req.reference_dir).is_dir():
        raise HTTPException(400,"Invalid local source or reference folder")
    key=uuid.uuid4().hex
    args=[sys.executable,"-m","engine.pipeline",str(Path(req.source).resolve()),str(JOBS/key),"--reference-dir",str(Path(req.reference_dir).resolve()),"--instructions",req.instructions]
    if req.broll_dir: args+=["--broll-dir",str(Path(req.broll_dir).resolve())]
    with (JOBS/(key+".log")).open("w") as log:
        subprocess.Popen(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    return {"id":key}

def job_path(key):
    if len(key)!=32 or any(c not in "0123456789abcdef" for c in key): raise HTTPException(404)
    return JOBS/key

@app.get("/jobs/{key}")
def status(key:str):
    p=job_path(key)/"report.json"
    if not p.exists(): return {"status":"starting","stages":[]}
    try: return json.loads(p.read_text())
    except json.JSONDecodeError: return {"status":"updating","stages":[]}

@app.get("/jobs/{key}/preview")
def preview(key:str):
    p=job_path(key)/"preview.mp4"
    if not p.is_file() or status(key).get("status") not in {"awaiting_visual_review","approved"}: raise HTTPException(404)
    return FileResponse(p,media_type="video/mp4")

@app.post("/jobs/{key}/approve")
def approve(key:str):
    p=job_path(key)/"report.json"
    report=status(key)
    if report.get("status")!="awaiting_visual_review": raise HTTPException(409,"Preview not ready")
    report["status"]="approved"
    tmp=p.with_suffix(".tmp")
    tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    tmp.replace(p)
    return {"status":"approved"}
