import subprocess
from fractions import Fraction
from .media import inspect

def audit(source,duration,width,height):
    info=inspect(source)
    if (info["width"],info["height"])!=(width,height) or not info["audio"] or abs(info["duration"]-duration)>.2 or abs(float(Fraction(info["fps"]))-30)>.05:
        raise ValueError("Technical quality check failed")
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(source),"-f","null","-"],check=True)
    return {"media":info,"technical_pass":True,"visual_review_required":True}
