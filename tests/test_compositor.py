import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from engine.compositor import compose

def ff(*args):
    return subprocess.check_output(["ffmpeg","-v","error","-y",*map(str,args)])

class CompositorTest(unittest.TestCase):
    def test_timed_alpha(self):
        with tempfile.TemporaryDirectory() as d:
            base,layer,out=[Path(d)/n for n in ("base.mp4","layer.mov","out.mp4")]
            ff("-f","lavfi","-i","color=blue:s=160x240:r=30:d=3","-f","lavfi","-i","sine=frequency=440:duration=3","-c:v","libx264","-c:a","aac",base)
            ff("-f","lavfi","-i","color=black@0:s=160x240:r=30:d=1,format=rgba,drawbox=x=0:y=0:w=80:h=240:color=red@1:t=fill:replace=1","-c:v","qtrle",layer)
            compose(base,[{"path":layer,"start":1,"end":2}],out,160,240)
            info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(out)]))
            v=next(s for s in info["streams"] if s["codec_type"]=="video")
            self.assertEqual((v["width"],v["height"],v["r_frame_rate"]),(160,240,"30/1"))
            self.assertTrue(any(s["codec_type"]=="audio" for s in info["streams"]))
            self.assertAlmostEqual(float(info["format"]["duration"]),3,delta=.1)
            for t in (.5,1.5,2.5):
                frame=ff("-ss",t,"-i",out,"-frames:v",1,"-f","rawvideo","-pix_fmt","rgb24","-")
                for x in (40,120):
                    offset=(120*160+x)*3
                    r,g,b=frame[offset:offset+3]
                    if t==1.5 and x==40:
                        self.assertGreater(r,b+100)
                    else:
                        self.assertGreater(b,r+100)

if __name__=="__main__":
    unittest.main()
