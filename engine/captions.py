import json
import subprocess
from pathlib import Path

def render(words,duration,destination, full_resolution=False):
    root=Path(__file__).resolve().parents[1]/"remotion"
    destination=Path(destination).resolve()
    destination.mkdir(parents=True,exist_ok=True)
    groups=[]
    for w in words:
        a,b=float(w["start"]),float(w["end"])
        if not 0<=a<b<=duration+.05: raise ValueError("Invalid caption time")
        if not groups or len(groups[-1]["words"])>=5 or a-groups[-1]["end"]>.4 or b-groups[-1]["start"]>3:
            groups.append({"start":a,"end":b,"words":[]})
        groups[-1]["words"].append({"text":w["text"].strip(),"start":a})
        groups[-1]["end"]=b
    if not groups:return []
    props=destination/"props.json"
    props.write_text(json.dumps({"groups":groups,"seconds":duration},ensure_ascii=False),encoding="utf-8")
    output=destination/"captions.mov"
    subprocess.run([str(root/"node_modules/.bin/remotion"),"render","src/index.tsx","Captions",str(output),"--props="+str(props),"--image-format=png","--pixel-format=yuva444p10le","--codec=prores","--prores-profile=4444","--scale=1" if full_resolution else "--scale=0.3333333333","--concurrency=2"],cwd=root,check=True)
    return [{"path":str(output),"start":0,"end":duration}]
