import subprocess
from pathlib import Path

def mix(source,destination,music=None,effect=None,cues=()):
    destination=Path(destination)
    if destination.exists(): raise FileExistsError(destination)
    args=["ffmpeg","-v","error","-i",str(source)]
    filters=["[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=75,acompressor=threshold=0.125:ratio=2.5[v]"]
    tracks=["[v]"]
    idx=1
    if music:
        args+=["-stream_loop","-1","-i",str(music)]
        filters+=["[v]asplit=2[main][side]",f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.12[m]","[m][side]sidechaincompress=threshold=0.025:ratio=6[duck]"]
        tracks=["[main]","[duck]"]; idx+=1
    if effect:
        for t in cues:
            if not 0<=t<86400: raise ValueError("Invalid cue")
            args+=["-i",str(effect)]
            filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.15,adelay={round(t*1000)}:all=1[e{idx}]")
            tracks.append(f"[e{idx}]");idx+=1
    filters.append("".join(tracks)+f"amix=inputs={len(tracks)}:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000[out]")
    subprocess.run(args+["-filter_complex",";".join(filters),"-map","0:v:0","-map","[out]","-c:v","copy","-c:a","aac","-b:a","192k",str(destination)],check=True)
    return destination
