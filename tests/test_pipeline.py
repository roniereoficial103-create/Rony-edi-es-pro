import tempfile
import unittest
import subprocess
from pathlib import Path
from unittest.mock import patch
from engine.pipeline import edit
from engine.quality import audit

class PipelineTest(unittest.TestCase):
    def test_preview(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"source.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=160x240:r=30:d=2","-f","lavfi","-i","sine=duration=2","-c:v","libx264","-c:a","aac",str(source)],check=True)
            speech={"cuts":[{"start":0,"end":2}],"edited_words":[]}
            with patch("engine.pipeline.visual.analyze",return_value={"analysis":{}}), patch("engine.pipeline.speech.analyze",return_value=speech), patch("engine.pipeline.director.direct",return_value={"duration":2,"motions":[]}):
                result=edit(source,root/"job",reference_dir=root)
            self.assertEqual(result["status"],"awaiting_visual_review")
            self.assertIn("quality",result["stages"])
            self.assertTrue(audit(result["preview"],2,720,1280)["technical_pass"])
            with self.assertRaises(ValueError):
                audit(result["preview"],2,160,240)
