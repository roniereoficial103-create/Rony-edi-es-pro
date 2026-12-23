"""Resumable rendering with source fingerprint and atomic checkpoints."""
import hashlib
import json
import math
from pathlib import Path
from .media import run, inspect

def render(source, destination, workdir, width=720, height=1280):
    source, destination, workdir = map(lambda p: Path(p).resolve(), (source,destination,workdir))
    if source == destination or destination.exists():
        raise ValueError("Choose a new destination")
    workdir.mkdir(parents=True, exist_ok=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    info = inspect(source)
    key = hashlib.sha256(json.dumps([digest,width,height,5,30,"v1"]).encode()).hexdigest()
    folder = workdir / key
    folder.mkdir(exist_ok=True)
    count = math.ceil(info["duration"]/5)
    files = []
    for i in range(count):
        part = folder / f"{i:06d}.mp4"
        duration = min(5,info["duration"]-i*5)
        if part.exists():
            try:
                run("ffmpeg","-v","error","-xerror","-i",str(part),"-f","null","-")
                if abs(inspect(part)["duration"]-duration)>0.2:
                    raise ValueError("Invalid duration")
            except Exception:
                part.unlink()
        if not part.exists():
            tmp = part.with_suffix(".partial.mp4")
            run("ffmpeg","-nostdin","-v","error","-y","-ss",str(i*5),"-i",str(source),"-t",str(duration),
                "-map","0:v:0","-an","-vf",f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30",
                "-c:v","libx264","-preset","ultrafast","-threads","2","-pix_fmt","yuv420p",str(tmp))
            run("ffmpeg","-v","error","-xerror","-i",str(tmp),"-f","null","-")
            tmp.replace(part)
        files.append(part)
        print(json.dumps({"segments_done":i+1,"segments_total":count}),flush=True)
    manifest = folder / "concat.txt"
    manifest.write_text("".join(f"file {p.name}\n" for p in files))
    tmp = destination.with_suffix(".partial.mp4")
    run("ffmpeg","-nostdin","-v","error","-y","-f","concat","-safe","1","-i",str(manifest),"-i",str(source),"-map","0:v:0","-map","1:a:0?","-c:v","copy","-c:a","aac","-movflags","+faststart",str(tmp))
    run("ffmpeg","-v","error","-xerror","-i",str(tmp),"-f","null","-")
    result = inspect(tmp)
    if abs(result["duration"]-info["duration"])>0.25:
        raise ValueError("Output duration mismatch")
    tmp.replace(destination)
    return result
