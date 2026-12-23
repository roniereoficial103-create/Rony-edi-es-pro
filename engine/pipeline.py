"""Run the currently implemented editing stages; never claim missing stages ran."""
import argparse
import json
from pathlib import Path
from . import references, visual, speech, director, assembly, motions, compositor, media, color, sound, captions, quality, masks, take_ingest, take_quality, stabilize, framing, broll_ai

def edit(source, workspace, reference_dir=None, instructions="", lut=None, music=None, effect=None, enable_captions=True, selective_color=False, final_4k=False, extra_takes=None, transition_style='fade', transition_seconds=.2, analyze_takes=False, stabilize_takes=False, auto_frame=False, broll_plan=None, broll_dir=None, visual_review=False, locked_job=None):
    width,height=(2160,3840) if final_4k else (720,1280)
    work=Path(workspace).resolve()
    work.mkdir(parents=True, exist_ok=False)
    report={"status":"running","stages":[],"review_required":True,
            "pending":["selective color","visual quality review"]}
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
        refs=[] if locked_project else stage("reference_analysis",lambda:[visual.analyze(p) for p in paths])
        sources=[source,*(extra_takes or [])]
        if analyze_takes:
            report["take_quality"]=stage("take_quality",lambda:take_quality.rank(sources))
        if stabilize_takes:
            folder=work/"stabilized"
            folder.mkdir()
            sources=stage("stabilization",lambda:[stabilize.stabilize(p,folder/f"take-{i:03d}.mp4") for i,p in enumerate(sources)])
        source=sources[0]
        if extra_takes:
            source=stage("take_transitions",lambda:take_ingest.prepare(sources,work/"takes",style=transition_style,seconds=transition_seconds,width=width,height=height))
        if locked_job:
            locked=Path(locked_job)
            transcript=json.loads((locked/"transcript.json").read_text(encoding="utf-8"))
            plan=json.loads((locked/"plan.json").read_text(encoding="utf-8"))
            report["locked_job"]=str(locked)
        else:
            transcript=stage("speech",lambda:speech.analyze(source))
            plan=stage("direction",lambda:director.direct(transcript,refs,instructions))
        (work/"transcript.json").write_text(json.dumps(transcript,ensure_ascii=False,indent=2),encoding="utf-8")
        (work/"plan.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
        edited=work/"edited.mp4"
        stage("assembly",lambda:assembly.assemble(source,transcript["cuts"],edited))
        graded=work/"graded.mp4"
        stage("color",lambda:color.grade(edited,graded,lut=lut))
        if selective_color:
            selected=work/"selective.mp4"
            stage("selective_color",lambda:masks.selective(graded,selected))
            graded=selected
            report["pending"].remove("selective color")
        layers=[]
        if locked_job:
            saved=Path(locked_job)/"broll_plan.json"
            broll_plan=str(saved) if saved.exists() else None
            broll_dir=None
        if broll_dir and not broll_plan:
            layers=stage("broll_ai",lambda:broll_ai.plan(broll_dir,transcript["edited_words"],plan["duration"]))
            (work/"broll_plan.json").write_text(json.dumps(layers,ensure_ascii=False,indent=2),encoding="utf-8")
        if broll_plan:
            def load_broll():
                items=json.loads(Path(broll_plan).read_text(encoding="utf-8"))
                result=[]
                for item in items:
                    start,end,offset=float(item["start"]),float(item["end"]),float(item.get("source_start",0))
                    path=Path(item["path"]).resolve()
                    if not 0<=start<end<=plan["duration"] or not 0<=offset or offset+end-start>media.inspect(path)["duration"]+.03:
                        raise ValueError("Invalid B-roll timing")
                    result.append({"path":str(path),"start":start,"end":end,"source_start":offset,"kind":"broll"})
                return result
            layers=stage("broll",load_broll)
            (work/"broll_plan.json").write_text(json.dumps(layers,ensure_ascii=False,indent=2),encoding="utf-8")
        (work/"broll_plan.json").write_text(json.dumps(layers,ensure_ascii=False,indent=2),encoding="utf-8")
        if not enable_broll:
            layers=[]
        if enable_motions:
            layers+=stage("motion",lambda:motions.render_layers(plan,work/"motions"))
        if enable_captions:
            layers+=stage("captions",lambda:captions.render(transcript["edited_words"],plan["duration"],work/"captions",full_resolution=final_4k))
        frame_plan=stage("framing",lambda:framing.analyze(graded)) if auto_frame else None
        report["framing"]=frame_plan
        composed=work/"composed.mp4"
        preview=work/("master_4k_review.mp4" if final_4k else "preview.mp4")
        stage("composition",lambda:compositor.compose(graded,layers,composed,width=width,height=height,framing=frame_plan))
        stage("sound",lambda:sound.mix(composed,preview,music=music,effect=effect,cues=[m["start"] for m in plan["motions"]]))
        audit=stage("quality",lambda:quality.audit(preview,plan["duration"],width,height))
        info=audit["media"]
        if (info["width"],info["height"])!=(width,height) or not info["audio"] or abs(info["duration"]-plan["duration"])>0.2:
            raise ValueError("Preview failed technical checks")
        if visual_review:
            review=stage("visual_review",lambda:visual.analyze(preview,purpose="review"))
            (work/"visual_review.json").write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding="utf-8")
            report["visual_review"]=review
        report.update(status="awaiting_visual_review",preview=str(preview),media=info)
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
    p.add_argument("--selective-color",action="store_true")
    p.add_argument("--final-4k",action="store_true")
    p.add_argument("--locked-job")
    p.add_argument("--replay-dir")
    p.add_argument("--no-motions",dest="enable_motions",action="store_false")
    p.add_argument("--no-broll",dest="enable_broll",action="store_false")
    p.add_argument("--locked-project")
    p.add_argument("--visual-review",action="store_true")
    p.add_argument("--broll-dir")
    p.add_argument("--broll-plan")
    p.add_argument("--auto-frame",action="store_true")
    p.add_argument("--analyze-takes",action="store_true")
    p.add_argument("--stabilize-takes",action="store_true")
    p.add_argument("--extra-takes",nargs="+")
    p.add_argument("--transition-style",default="fade")
    p.add_argument("--transition-seconds",type=float,default=.2)
    p.add_argument("--lut")
    p.add_argument("--music")
    p.add_argument("--effect")
    p.add_argument("--no-captions",dest="enable_captions",action="store_false")
    print(json.dumps(edit(**vars(p.parse_args())),ensure_ascii=False,indent=2))
