import unittest
from engine.framing import recommend
class FramingTest(unittest.TestCase):
    def test_no_faces(self):
        self.assertEqual(recommend(1920,1080,[])["mode"],"fit")
    def test_multiple_faces(self):
        self.assertEqual(recommend(1920,1080,[(100,100,100,100),(1700,100,100,100)])["mode"],"fit")
    def test_center_face(self):
        r=recommend(1920,1080,[(900,100,100,100)])
        self.assertEqual(r["mode"],"crop")
        self.assertLessEqual(r["x"],900)
        self.assertGreaterEqual(r["x"]+r["width"],1000)
