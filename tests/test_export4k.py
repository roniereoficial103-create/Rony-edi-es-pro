import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from engine.media import run
from engine.transitions import join
from engine.pipeline import edit
from engine.quality import audit

class ExportTest(unittest.TestCase):
    def test_transition_and_4k(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ("red","blue"):
                run("ffmpeg","-v","error","-f","lavfi","-i",f"color={name}:s=160x240:r=30:d=1","-f","lavfi","-i","sine=duration=1","-c:v","libx264","-c:a","aac",str(root/f"{name}.mp4"))
            source=join(root/"red.mp4",root/"blue.mp4",root/"joined.mp4",seconds=.3,width=160,height=240)
            audit(source,1.7,160,240)
            transcript={"cuts":[{"start":0,"end":1.7}],"edited_words":[]}
            with patch("engine.pipeline.visual.analyze",return_value={"analysis":{}}),patch("engine.pipeline.speech.analyze",return_value=transcript),patch("engine.pipeline.director.direct",return_value={"duration":1.7,"motions":[]}):
                result=edit(source,root/"job",reference_dir=root,final_4k=True)
            self.assertTrue(audit(result["preview"],1.7,2160,3840)["technical_pass"])
