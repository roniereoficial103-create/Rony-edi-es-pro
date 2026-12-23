import subprocess
from pathlib import Path

def selective(source,destination,person=.04,background=-.03):
    import cv2
    import numpy as np
    import mediapipe as mp
    from .media import inspect
    if not -.2<=person<=.2 or not -.2<=background<=.2:
        raise ValueError("Invalid brightness")
    source,destination=Path(source).resolve(),Path(destination).resolve()
    if destination.exists(): raise FileExistsError(destination)
    info=inspect(source)
    w,h=info["width"],info["height"]
    cap=cv2.VideoCapture(str(source))
    fps=cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or fps<=0:
        cap.release()
        raise ValueError("Invalid source")
    tmp=destination.with_suffix(".partial.mp4")
    proc=None
    try:
        proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{w}x{h}","-r",str(fps),"-i","-","-i",str(source),"-map","0:v","-map","1:a?","-c:v","libx264","-pix_fmt","yuv420p","-crf","18","-c:a","copy",str(tmp)],stdin=subprocess.PIPE)
        previous=None
        count=0
        with mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1) as model:
            while True:
                ok,frame=cap.read()
                if not ok: break
                mask=model.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).segmentation_mask
                if mask is None: raise RuntimeError("Missing matte")
                mask=cv2.GaussianBlur(np.clip((mask-.15)/.7,0,1),(7,7),0)
                if previous is not None: mask=.85*mask+.15*previous
                previous=mask
                delta=(background+(person-background)*mask)*255
                result=np.clip(frame.astype(np.float32)+delta[:,:,None],0,255).astype(np.uint8)
                proc.stdin.write(result.tobytes())
                count+=1
        proc.stdin.close()
        if proc.wait()!=0 or not count: raise RuntimeError("Matte render failed")
        if abs(inspect(tmp)["duration"]-info["duration"])>.2: raise ValueError("Matte timing mismatch")
        tmp.replace(destination)
    finally:
        cap.release()
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait()
        tmp.unlink(missing_ok=True)
    return destination
