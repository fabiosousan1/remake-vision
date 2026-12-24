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
    def test_impacto_pro_hook_effects_progress_and_cues(self):
        caps=[{'text':w,'startMs':i*450,'endMs':i*450+380} for i,w in enumerate('Você está invisível para o cliente certo conteúdo forte vende confiança todos os dias'.split())]
        caps += [{'text':'30','startMs':9000,'endMs':9400},{'text':'clientes','startMs':9500,'endMs':10000}]
        p=build_plan(36,caps,{'preset':'impacto','brand':{'name':'Fábio Sousa N1','signature':'@fabiosousan1','cta':'Comenta MAGNÉTICO'}})
        self.assertEqual(p['templateId'],'vision-impacto-pro-v2')
        self.assertEqual(p['hookScene']['title'],'Você está invisível para')
        self.assertEqual(p['hookScene']['effect'],'hook-slam');self.assertLessEqual(p['hookScene']['end'],2.1)
        self.assertTrue(p['progressBar']);self.assertTrue(p['brandIntro'])
        self.assertTrue(all(scene['punchIn'] for scene in p['scenes']))
        self.assertTrue({scene['effect'] for scene in p['scenes']} <= {'word-slam','card-check','number-count'})
        self.assertGreaterEqual(len({scene['zoom'] for scene in p['scenes']}),2)
        self.assertEqual(cue_plan(36,p),p['audioCues'])
        self.assertIn('impact',{cue['kind'] for cue in p['audioCues']})
    def test_progress_bar_only_above_30_seconds(self):
        self.assertFalse(build_plan(30,self.words()[:70],{'preset':'impacto'})['progressBar'])
        self.assertTrue(build_plan(30.1,self.words()[:70],{'preset':'impacto'})['progressBar'])
    def test_other_presets_stay_contained(self):
        for preset in ('autoridade','tutorial'):
            p=build_plan(36,self.words(),{'preset':preset})
            self.assertIsNone(p['hookScene']);self.assertFalse(p['progressBar']);self.assertFalse(p['brandIntro'])
            self.assertTrue(all(scene['effect']=='standard' and not scene['punchIn'] for scene in p['scenes']))
if __name__=='__main__':unittest.main()
