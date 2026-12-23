"""Join explicitly ordered takes before transcription so all timings are regenerated."""
from pathlib import Path
from .transitions import join
from .media import inspect

def prepare(sources, workspace, style="fade", seconds=.2, width=2160,height=3840):
    sources=[Path(p).resolve() for p in sources]
    if not sources or any(not p.is_file() for p in sources):
        raise ValueError("Provide existing takes in intended order")
    workspace=Path(workspace)
    workspace.mkdir(parents=True,exist_ok=False)
    current=sources[0]
    for i,source in enumerate(sources[1:],1):
        current=join(current,source,workspace/f"joined-{i:03d}.mp4",style=style,seconds=seconds,width=width,height=height)
    return current
