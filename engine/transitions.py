"""Join two independent takes with overlapping picture and sound."""
from pathlib import Path
from .media import run, inspect

def join(first,second,destination,style="fade",seconds=.4,width=720,height=1280):
    if style not in {"fade","smoothleft","smoothright","fadeblack","circleopen"} or not .1<=seconds<=1:
        raise ValueError("Invalid transition")
    a,b=inspect(first),inspect(second)
    if not a["audio"] or not b["audio"] or min(a["duration"],b["duration"])<=seconds:
        raise ValueError("Both takes need audio and sufficient duration")
    destination=Path(destination)
    if destination.exists(): raise FileExistsError(destination)
    tmp=destination.with_suffix(".partial.mp4")
    filters=[]
    for i in range(2):
        filters.append(f"[{i}:v]fps=30,scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv444p,settb=1/30,setpts=PTS-STARTPTS[v{i}]")
        filters.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}]")
    filters += [f"[v0][v1]xfade=transition={style}:duration={seconds}:offset={a['duration']-seconds}[v]",f"[a0][a1]acrossfade=d={seconds}:c1=tri:c2=tri[a]"]
    try:
        run("ffmpeg","-v","error","-filter_complex_threads","1","-i",str(first),"-i",str(second),"-filter_complex",";".join(filters),"-map","[v]","-map","[a]","-c:v","libx264","-threads","2","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac",str(tmp))
        run("ffmpeg","-v","error","-xerror","-i",str(tmp),"-f","null","-")
        if abs(inspect(tmp)["duration"]-(a["duration"]+b["duration"]-seconds))>.2: raise ValueError("Transition timing mismatch")
        tmp.replace(destination)
    finally:
        tmp.unlink(missing_ok=True)
    return destination
