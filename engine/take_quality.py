"""Measure visual quality without changing narrative order."""
from pathlib import Path

def analyze(source):
    import cv2
    import numpy as np
    cap=cv2.VideoCapture(str(source))
    previous=None
    sharpness=[]
    motion=[]
    try:
        fps=cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or fps<=0: raise ValueError("Invalid video")
        stride=max(1,round(fps/10))
        i=0
        while True:
            ok,frame=cap.read()
            if not ok: break
            i+=1
            if (i-1)%stride: continue
            gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
            gray=cv2.resize(gray,(480,round(gray.shape[0]*480/gray.shape[1])))
            sharpness.append(float(cv2.Laplacian(gray,cv2.CV_64F).var()))
            if previous is not None:
                points=cv2.goodFeaturesToTrack(previous,100,.01,8)
                if points is not None:
                    nxt,status,_=cv2.calcOpticalFlowPyrLK(previous,gray,points,None)
                    if nxt is not None and status is not None:
                        valid=status.ravel()==1
                        if valid.sum()>=10:
                            shift=np.median((nxt-points)[valid].reshape(-1,2),axis=0)
                            motion.append(float(np.linalg.norm(shift)))
            previous=gray
        if not sharpness: raise ValueError("No frames")
        return {"source":str(Path(source)),"sharpness":float(np.median(sharpness)),
                "motion_p90":float(np.percentile(motion,90)) if motion else None,
                "samples":len(sharpness),"review_required":True}
    finally:
        cap.release()

def rank(sources):
    results=[analyze(p) for p in sources]
    return sorted(results,key=lambda r:r["sharpness"]/(1+(r["motion_p90"] if r["motion_p90"] is not None else 20)),reverse=True)
