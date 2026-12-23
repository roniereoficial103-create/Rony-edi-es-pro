"""Core media operations. Requires FFmpeg and FFprobe."""
import json
import subprocess
from pathlib import Path

def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout

def inspect(source):
    data = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(source)))
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    return {"width": video["width"], "height": video["height"],
            "duration": float(data["format"]["duration"]),
            "fps": video["avg_frame_rate"],
            "audio": any(s["codec_type"] == "audio" for s in data["streams"])}

def preview(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or destination.exists():
        raise ValueError("Destination must be a new file")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.stem + ".partial.mp4")
    try:
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source),
            "-map", "0:v:0", "-map", "0:a:0?", "-vf",
            "scale=720:1280:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-movflags", "+faststart", str(temporary))
        run("ffmpeg", "-v", "error", "-xerror", "-i", str(temporary), "-f", "null", "-")
        result = inspect(temporary)
        temporary.rename(destination)
        return result
    finally:
        temporary.unlink(missing_ok=True)
