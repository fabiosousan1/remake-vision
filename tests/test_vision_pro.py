import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'ponte-windows'))
from vision_profissional_n1 import build_plan,settings,validate_captions,srt
from sonorizacao_n1 import cue_plan
class VisionPro(unittest.TestCase):
    def words(self):return [{'text':str(i) if i%13==0 else 'conteúdo','startMs':i*400,'endMs':i*400+350} for i in range(80)]
    def test_all_presets_and_frame_cues(self):
        for preset in ('impacto','autoridade','tutorial'):
            p=build_plan(33,self.words(),{'preset':preset})
            self.assertEqual(p['compositionId'],'VISIONPro');self.assertGreater(len(p['scenes']),2)
            self.assertTrue(p['audio']['music']);self.assertTrue(p['audio']['sfx'])
            self.assertEqual(cue_plan(33,p),p['audioCues'])
            for cue in p['audioCues']:self.assertAlmostEqual(cue['time']*30,round(cue['time']*30))
            self.assertEqual(p['safeZone']['bottom'],360)
    def test_reference_changes_rhythm_without_copying_words(self):
        a=build_plan(33,self.words(),{'preset':'impacto'},{'ritmo':2.8,'title':'marca de terceiro'})
        b=build_plan(33,self.words(),{'preset':'impacto'},{'ritmo':6.5})
        self.assertNotEqual(a['scenes'],b['scenes']);self.assertNotIn('terceiro',str(a['scenes']))
    def test_transcript_time_and_text_validation(self):
        for caps in ([{'text':'abc','startMs':-1,'endMs':900}],[{'text':'','startMs':0,'endMs':900}],[{'text':'abc','startMs':0,'endMs':11000}],[{'text':'abc','startMs':float('nan'),'endMs':900}]):
            with self.assertRaises(ValueError):validate_captions(caps,10)
    def test_no_speech_has_no_fabricated_text(self):
        p=build_plan(4,[],{'preset':'impacto'});self.assertEqual(p['pages'],[]);self.assertEqual(p['scenes'],[])
    def test_corrected_words_reach_export(self):
        caps=[{'text':'Nome corrigido','startMs':0,'endMs':700}]
        p=build_plan(1,caps,{'preset':'impacto'});self.assertEqual(p['captions'][0]['text'],'Nome corrigido');self.assertIn('Nome corrigido',srt(p['captions']))
    def test_brand_rejects_arbitrary_remote_media(self):
        for value in ({'brand':{'logo':'https://invalid/logo.png'}},{'brand':{'color':'#ffffff'}},{'preset':'fake'}):
            with self.assertRaises(ValueError):settings(value)
    def test_subtitle_export_without_burn(self):
        p=build_plan(33,self.words(),{'preset':'tutorial','burnCaptions':False});self.assertFalse(p['burnCaptions']);self.assertIn('-->',srt(p['captions']))
if __name__=='__main__':unittest.main()
