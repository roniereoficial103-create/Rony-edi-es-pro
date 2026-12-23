"""Assemble approved cut ranges into a new video."""
from pathlib import Path
import tempfile
import math
from .media import run, inspect

def assemble(source, cuts, destination):
    source,destination=Path(source).resolve(),Path(destination).resolve()
    if source==destination or destination.exists():
        raise ValueError("Choose a new output file")
    info=inspect(source)
    if not cuts:
        raise ValueError("Empty timeline")
    previous=0
    filters=[]
    labels=[]
    for i,cut in enumerate(cuts):
        a,b=float(cut["start"]),float(cut["end"])
        if not (math.isfinite(a) and math.isfinite(b) and previous<=a<b<=info["duration"]):
            raise ValueError("Invalid or overlapping cut")
        previous=b
        filters.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]")
        labels.append(f"[v{i}]")
        if info["audio"]:
            filters.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}]")
            labels.append(f"[a{i}]")
    filters.append("".join(labels)+f"concat=n={len(cuts)}:v=1:a={int(info['audio'])}[v]"+("[a]" if info["audio"] else ""))
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        tmp=Path(folder)/"assembly.mp4"
        args=["ffmpeg","-nostdin","-v","error","-i",str(source),"-filter_complex",";".join(filters),"-map","[v]"]
        if info["audio"]:
            args+=["-map","[a]","-c:a","aac"]
        args+=["-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",str(tmp)]
        run(*args)
        run("ffmpeg","-v","error","-xerror","-i",str(tmp),"-f","null","-")
        result=inspect(tmp)
        expected=sum(float(c["end"])-float(c["start"]) for c in cuts)
        if abs(result["duration"]-expected)>max(.25,len(cuts)*.05):
            raise ValueError("Unexpected output duration")
        tmp.rename(destination)
    return result
