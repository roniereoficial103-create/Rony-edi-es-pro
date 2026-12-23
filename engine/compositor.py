"""Composite motion layers on the edited timeline, preserving source audio."""
import math
import subprocess
from pathlib import Path

def compose(source, layers, destination, width=2160, height=3840, framing=None):
    source=Path(source).resolve()
    destination=Path(destination).resolve()
    if source==destination or destination.exists():
        raise ValueError("Choose a new output path")
    if width<=0 or height<=0 or width%2 or height%2:
        raise ValueError("Invalid output dimensions")
    args=["ffmpeg","-nostdin","-v","error","-xerror","-y","-i",str(source)]
    crop=""
    if framing and framing.get("mode")=="crop":
        x,w,h=(int(framing[k]) for k in ("x","width","height"))
        if x<0 or min(w,h)<2: raise ValueError("Invalid crop")
        crop=f"crop={w}:{h}:{x}:0,"
    filters=[f"[0:v]fps=30,{crop}scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,setpts=PTS-STARTPTS[v0]"]
    for i,layer in enumerate(layers,1):
        start,end=float(layer["start"]),float(layer["end"])
        if not (math.isfinite(start) and math.isfinite(end) and 0<=start<end):
            raise ValueError("Invalid layer interval")
        args+=["-i",str(Path(layer["path"]).resolve())]
        offset=float(layer.get("source_start",0))
        if not math.isfinite(offset) or offset<0: raise ValueError("Invalid source offset")
        scale=f"scale={width}:{height}"
        if layer.get("kind")=="broll":
            scale+=f":force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2"
        filters.append(f"[{i}:v]fps=30,{scale},format=yuva444p,trim=start={offset:.6f}:duration={end-start:.6f},setpts=PTS-STARTPTS+{start:.6f}/TB[m{i}]")
        filters.append(f"[v{i-1}][m{i}]overlay=eof_action=pass:repeatlast=0:enable='gte(t,{start:.6f})*lt(t,{end:.6f})'[v{i}]")
    destination.parent.mkdir(parents=True,exist_ok=True)
    tmp=destination.with_suffix(".partial.mp4")
    args+=["-filter_complex_threads","1","-filter_complex",";".join(filters),"-map",f"[v{len(layers)}]","-map","0:a?","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",str(tmp)]
    try:
        subprocess.run(args,check=True)
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(tmp),"-f","null","-"],check=True)
        tmp.replace(destination)
    finally:
        tmp.unlink(missing_ok=True)
    return destination
