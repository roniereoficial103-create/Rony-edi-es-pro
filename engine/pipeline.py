"""Run the currently implemented editing stages; never claim missing stages ran."""
import argparse
import json
from pathlib import Path
from . import references, visual, speech, director, assembly, motions, compositor, media

def edit(source, workspace, reference_dir=None, instructions=""):
    work=Path(workspace).resolve()
    work.mkdir(parents=True, exist_ok=False)
    report={"status":"running","stages":[],"review_required":True,
            "pending":["selective color","animated captions","sound design","visual quality review"]}
    def save():
        (work/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    def stage(name, fn):
        report["current_stage"]=name
        save()
        value=fn()
        report["stages"].append(name)
        save()
        return value
    try:
        if reference_dir:
            paths=sorted(p for p in Path(reference_dir).rglob("*") if p.suffix.lower() in {".mp4",".mov",".mkv",".webm"})
        else:
            paths=[Path(x["path"]) for x in stage("reference_sync",lambda:references.sync(work/"references"))]
        if not paths:
            raise ValueError("No reference videos")
        refs=stage("reference_analysis",lambda:[visual.analyze(p) for p in paths])
        transcript=stage("speech",lambda:speech.analyze(source))
        plan=stage("direction",lambda:director.direct(transcript,refs,instructions))
        (work/"plan.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
        edited=work/"edited.mp4"
        stage("assembly",lambda:assembly.assemble(source,transcript["cuts"],edited))
        layers=stage("motion",lambda:motions.render_layers(plan,work/"motions"))
        preview=work/"preview.mp4"
        stage("composition",lambda:compositor.compose(edited,layers,preview,width=720,height=1280))
        info=stage("technical_check",lambda:media.inspect(preview))
        if (info["width"],info["height"])!=(720,1280) or not info["audio"] or abs(info["duration"]-plan["duration"])>0.2:
            raise ValueError("Preview failed technical checks")
        report.update(status="partial_preview",preview=str(preview),media=info)
    except Exception as exc:
        report.update(status="failed",error=str(exc))
        raise
    finally:
        save()
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("workspace")
    p.add_argument("--reference-dir")
    p.add_argument("--instructions",default="")
    print(json.dumps(edit(**vars(p.parse_args())),ensure_ascii=False,indent=2))
