import subprocess
import tempfile
import shutil
from pathlib import Path

def grade(source, destination, lut=None, brightness=0, saturation=1):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if destination.exists() or not -.2 <= brightness <= .2 or not 0 <= saturation <= 2:
        raise ValueError("Invalid color settings or output")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        filters=[]
        if lut:
            shutil.copyfile(lut, Path(tmp)/"technical.cube")
            filters.append("lut3d=file=technical.cube:interp=tetrahedral")
        filters.append(f"eq=brightness={brightness}:saturation={saturation}")
        out=Path(tmp)/"color.mp4"
        subprocess.run(["ffmpeg","-v","error","-filter_threads","1","-i",str(source),"-map","0:v:0","-map","0:a?","-vf",",".join(filters),"-c:v","libx264","-crf","18","-c:a","copy",str(out)],cwd=tmp,check=True)
        out.replace(destination)
    return destination
