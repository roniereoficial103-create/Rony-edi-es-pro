"""Render independent motion assets from an editorial plan."""
import json
import math
import re
import subprocess
from pathlib import Path
from .media import inspect, run

def render_layers(plan, destination, accent="#B7F43A", mode="overlay"):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}",accent) or mode not in {"overlay","fullscreen"}:
        raise ValueError("Invalid motion style")
    root=Path(__file__).resolve().parents[1]/"remotion"
    cli=root/"node_modules"/".bin"/"remotion"
    if not cli.exists():
        raise RuntimeError("Install Remotion dependencies first")
    destination=Path(destination).resolve()
    destination.mkdir(parents=True,exist_ok=True)
    layers=[]
    for i,motion in enumerate(plan["motions"]):
        start,end=float(motion["start"]),float(motion["end"])
        if not (math.isfinite(start) and math.isfinite(end) and 0<=start<end<=plan["duration"] and end-start>=1):
            raise ValueError("Invalid motion timing")
        headline=motion["headline"]
        if not isinstance(headline,str) or not 0<len(headline)<=120:
            raise ValueError("Invalid headline")
        props=destination/f"motion-{i:03d}.json"
        props.write_text(json.dumps({"headline":headline,"accent":accent,"seconds":end-start,"mode":mode,"style":motion.get("style","editorial") if motion.get("style") in {"editorial","depth","orbit","phone","cards","cinematic"} else "editorial"},ensure_ascii=False),encoding="utf-8")
        output=destination/f"motion-{i:03d}.mov"
        if output.exists():
            raise FileExistsError(output)
        tmp=output.with_suffix(".partial.mov")
        subprocess.run([str(cli),"render","src/index.tsx","Motion",str(tmp),"--props="+str(props),"--image-format=png","--pixel-format=yuva444p10le","--codec=prores","--prores-profile=4444","--concurrency=2"],cwd=root,check=True)
        run("ffmpeg","-v","error","-xerror","-i",str(tmp),"-f","null","-")
        info=inspect(tmp)
        if (info["width"],info["height"])!=(2160,3840) or abs(info["duration"]-(end-start))>.1:
            raise ValueError("Unexpected motion dimensions or duration")
        tmp.replace(output)
        layers.append({"path":str(output),"start":start,"end":end,"mode":mode})
    return layers
