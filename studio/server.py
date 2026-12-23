"""Local-only studio server. Run from repository root."""
import json
import sys
import uuid
import subprocess
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

ROOT=Path(__file__).resolve().parents[1]
JOBS=ROOT/"studio_jobs"
JOBS.mkdir(exist_ok=True)
app=FastAPI()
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
    if not p.is_file() or status(key).get("status")!="awaiting_visual_review": raise HTTPException(404)
    return FileResponse(p,media_type="video/mp4")
