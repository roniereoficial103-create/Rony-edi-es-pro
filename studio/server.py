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
    final_4k: bool=False
    enable_motions: bool=True
    enable_broll: bool=True
    enable_captions: bool=True

@app.get("/")
def index():
    return FileResponse(ROOT/"studio"/"index.html")

@app.post("/jobs")
def create(req:EditRequest):
    return launch(req)

def launch(req:EditRequest, locked=None):
    return launch(req)

def launch(req,locked_job=None):
    if not Path(req.source).is_file() or not Path(req.reference_dir).is_dir():
        raise HTTPException(400,"Invalid local source or reference folder")
    key=uuid.uuid4().hex
    (JOBS/(key+".request.json")).write_text(req.model_dump_json(),encoding="utf-8")
    args=[sys.executable,"-m","engine.pipeline",str(Path(req.source).resolve()),str(JOBS/key),"--reference-dir",str(Path(req.reference_dir).resolve()),"--instructions",req.instructions]
    if locked_job: args+=["--locked-job",str(locked_job)]
    if locked: args+=["--locked-project",str(locked)]
    if not req.enable_motions: args+=["--no-motions"]
    if not req.enable_broll: args+=["--no-broll"]
    if not req.enable_captions: args+=["--no-captions"]
    if req.final_4k: args+=["--final-4k"]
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
    folder=job_path(key)
    p=folder/"preview.mp4"
    if not p.exists(): p=folder/"master_4k_review.mp4"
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

class RevisionRequest(BaseModel):
    instructions:str

@app.post("/jobs/{key}/revise")
def revise(key:str,req:RevisionRequest):
    job_path(key)
    if status(key).get("status") not in {"awaiting_visual_review","approved","failed"}:
        raise HTTPException(409,"Wait for current job")
    original=JOBS/(key+".request.json")
    if not original.is_file(): raise HTTPException(404,"Original project inputs unavailable")
    command=req.instructions.strip()
    if not command or len(command)>4000: raise HTTPException(400,"Invalid revision command")
    previous=EditRequest.model_validate_json(original.read_text(encoding="utf-8"))
    previous.instructions+="\nRevision: "+command
    result=create(previous)
    (JOBS/(result["id"]+".parent")).write_text(key)
    return result

@app.post("/jobs/{key}/export")
def export(key:str):
    job_path(key)
    if status(key).get("status")!="approved": raise HTTPException(409,"Approve preview first")
    original=JOBS/(key+".request.json")
    if not original.is_file(): raise HTTPException(404)
    req=EditRequest.model_validate_json(original.read_text(encoding="utf-8"))
    req.final_4k=True
    folder=job_path(key)
    if not all((folder/name).is_file() for name in ("transcript.json","plan.json","broll_plan.json")): raise HTTPException(409,"Approved timeline unavailable; regenerate preview")
    return launch(req,locked_job=folder)

@app.get("/jobs/{key}/download")
def download(key:str):
    p=job_path(key)/"master_4k_review.mp4"
    if status(key).get("status")!="approved" or not p.is_file(): raise HTTPException(409,"Approve 4K master first")
    return FileResponse(p,media_type="video/mp4",filename="Rony-4K.mp4")

@app.get("/jobs/{key}/timeline")
def timeline(key:str):
    folder=job_path(key)
    result={}
    for name in ("plan","transcript","broll_plan"):
        p=folder/(name+".json")
        if not p.is_file(): raise HTTPException(409,"Timeline not ready")
        result[name]=json.loads(p.read_text(encoding="utf-8"))
    return result

@app.get("/jobs/{key}/timeline")
def timeline(key:str):
    folder=job_path(key)
    def read(name,default):
        p=folder/name
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else default
    plan=read("plan.json",{})
    transcript=read("transcript.json",{})
    if not plan: raise HTTPException(409,"Timeline not ready")
    cursor=0
    video=[]
    for cut in transcript.get("cuts",[]):
        length=cut["end"]-cut["start"]
        video.append({"start":cursor,"end":cursor+length,"label":"Take","source_start":cut["start"]})
        cursor+=length
    return {"duration":plan["duration"],"tracks":{
        "video":video,
        "audio":[{"start":0,"end":plan["duration"],"label":"Voz original"}],
        "motions":plan.get("motions",[]),
        "broll":read("broll_plan.json",[]),
        "captions":transcript.get("edited_words",[])
    }}

class LayerRequest(BaseModel):
    motions:bool=True
    broll:bool=True
    captions:bool=True

@app.post("/jobs/{key}/layers")
def layers(key:str, settings:LayerRequest):
    folder=job_path(key)
    if status(key).get("status") not in {"approved","awaiting_visual_review"}: raise HTTPException(409)
    original=JOBS/(key+".request.json")
    if not original.is_file() or not (folder/"transcript.json").is_file(): raise HTTPException(409)
    req=EditRequest.model_validate_json(original.read_text(encoding="utf-8"))
    req.enable_motions=settings.motions
    req.enable_broll=settings.broll
    req.enable_captions=settings.captions
    return launch(req,locked=folder)
