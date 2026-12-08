import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ponte-windows'))
from modelo_profissional_n1 import build_plan

PROFILE={'destaque':'BAC707','zoom_max':1.034,'referencias':[{'duracao':26.3}]}


class ProfessionalTests(unittest.TestCase):
    def test_preview_clips_captions_without_changing_source_timing(self):
        plan=build_plan(66,[(0,1,'Olá'),(10,14,'mundo'),(40,41,'fim')],PROFILE,preview_seconds=12,render_scale=.5)
        self.assertEqual(plan['duration'],12)
        self.assertEqual([(c['startMs'],c['endMs']) for c in plan['captions']],[(0,1000),(10000,12000)])
        self.assertEqual(plan['renderScale'],.5)
        self.assertTrue(plan['preview'])

    def test_full_clip_and_empty_speech_are_supported(self):
        plan=build_plan(66.46,[],PROFILE)
        self.assertEqual(plan['duration'],66.46)
        self.assertFalse(plan['preview'])
        self.assertEqual(plan['captions'],[])
        self.assertTrue(plan['template']['graphics'])
        self.assertEqual(plan['template']['cycleSeconds'],26.3)

    def test_invalid_preview_and_scale_are_rejected(self):
        for kwargs in ({'preview_seconds':0},{'preview_seconds':67},{'render_scale':.25}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):build_plan(66,[],PROFILE,**kwargs)

    def test_model_configuration_stays_on_portrait_canvas(self):
        plan=build_plan(4,[(0,1,'Curso')],PROFILE,'legendas por frases')
        self.assertFalse(plan['template']['zoom'])
        self.assertFalse(plan['template']['graphics'])
        for key in ('hero','raw'):
            rect=plan['template']['layout'][key]
            self.assertGreaterEqual(rect['x'],0)
            self.assertGreaterEqual(rect['y'],0)
            self.assertLessEqual(rect['x']+rect['width'],1080)
            self.assertLessEqual(rect['y']+rect['height'],1920)


if __name__=='__main__':unittest.main()
