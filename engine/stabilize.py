"""Optional stabilization; preserves original audio and checks duration."""
from pathlib import Path
import tempfile
import subprocess
from .media import inspect

def stabilize(source,destination):
    source,destination=Path(source).resolve(),Path(destination).resolve()
    if destination.exists(): raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        def run(*args):
            subprocess.run(["ffmpeg","-nostdin","-v","error",*args],cwd=folder,check=True)
        run("-i",str(source),"-vf","vidstabdetect=shakiness=4:accuracy=12:result=motion.trf","-an","-f","null","-")
        out=Path(folder)/"stable.mp4"
        run("-i",str(source),"-vf","vidstabtransform=input=motion.trf:smoothing=10:optzoom=1:maxshift=24:maxangle=0.04","-map","0:v:0","-map","0:a?","-c:v","libx264","-crf","18","-c:a","copy",str(out))
        run("-xerror","-i",str(out),"-f","null","-")
        a,b=inspect(source),inspect(out)
        if abs(a["duration"]-b["duration"])>.2 or a["audio"]!=b["audio"] or (a["width"],a["height"])!=(b["width"],b["height"]):
            raise ValueError("Stabilization changed media properties")
        out.replace(destination)
    return destination
