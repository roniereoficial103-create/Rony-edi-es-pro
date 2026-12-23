import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from engine.broll_ai import plan

class BrollTest(unittest.TestCase):
    def test_validation(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d,"take.mp4").touch()
            with patch("engine.broll_ai.visual.analyze",return_value={"duration":8,"analysis":{}}),patch("engine.broll_ai.infer") as ai:
                ai.return_value={"clips":[{"id":0,"start":1,"end":3,"source_start":2}]}
                self.assertEqual(plan(d,[],10)[0]["kind"],"broll")
                ai.return_value={"clips":[]}
                self.assertEqual(plan(d,[],10),[])
                ai.return_value={"clips":[{"id":0,"start":1,"end":3,"source_start":7}]}
                with self.assertRaises(ValueError): plan(d,[],10)
