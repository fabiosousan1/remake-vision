import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'ponte-windows'))
from vision_profissional_n1 import build_plan,settings,validate_captions,srt,cinematic_variant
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
    def test_tutorial_stays_contained(self):
        p=build_plan(36,self.words(),{'preset':'tutorial'})
        self.assertIsNone(p['hookScene']);self.assertFalse(p['progressBar']);self.assertFalse(p['brandIntro']);self.assertFalse(p['cinematic'])
        self.assertTrue(all(scene['effect']=='standard' and not scene['punchIn'] for scene in p['scenes']))
    def test_authority_cinematic_opening_steps_and_discreet_cues(self):
        caps=[{'text':w,'startMs':i*450,'endMs':i*450+380} for i,w in enumerate('Você está invisível para o cliente certo conteúdo forte gera confiança conversa qualificada todos os dias'.split())]
        caps += [{'text':'30','startMs':9000,'endMs':9400},{'text':'clientes','startMs':9500,'endMs':10000}]
        p=build_plan(36,caps,{'preset':'autoridade','brand':{'name':'Fábio Sousa N1','signature':'@fabiosousan1','cta':'Comenta MAGNÉTICO','color':'laranja'}})
        self.assertEqual(p['preset'],'autoridade');self.assertEqual(p['templateId'],'vision-autoridade-cinematografica-editorial-v4-imagens-grandes')
        self.assertTrue(p['cinematic']);self.assertEqual(p['captionStyle'],'clean');self.assertTrue(p['brandIntro']);self.assertFalse(p['progressBar'])
        self.assertEqual(p['hookScene']['kind'],'authority-opening');self.assertEqual(p['hookScene']['effect'],'cinematic-opening')
        self.assertEqual(p['hookScene']['title'],'Você está invisível para');self.assertLessEqual(p['hookScene']['end'],2.45)
        self.assertTrue({scene['effect'] for scene in p['scenes']} <= {'authority-word','authority-step','authority-number'})
        self.assertTrue(all(scene['punchIn'] and scene['zoom']<=1.075 for scene in p['scenes']))
        steps=[scene['step'] for scene in p['scenes'] if scene['kind']=='card']
        self.assertEqual(steps,list(range(1,len(steps)+1)))
        self.assertTrue(all(scene['proofText']==scene['title'] for scene in p['scenes']))
        self.assertNotIn('impact',{cue['kind'] for cue in p['audioCues']})
        self.assertTrue(any(scene.get('checklistItems') for scene in p['scenes']))
        self.assertEqual(cue_plan(36,p),p['audioCues'])
    def test_authority_big_images_follow_speech(self):
        self.assertEqual(cinematic_variant('pediu para o ChatGPT criar'),'tool')
        self.assertEqual(cinematic_variant('publicou e ninguém comentou'),'storyboard')
        self.assertEqual(cinematic_variant('crie cinco posts para o Instagram'),'search')
        self.assertEqual(cinematic_variant('dificuldades do meu público'),'storyboard')
        self.assertEqual(cinematic_variant('me segue aqui eu ensino na prática'),'comment')
        caps=[{'text':w,'startMs':i*500,'endMs':i*500+420} for i,w in enumerate('Você pediu para o ChatGPT criar conteúdo publicou ninguém comentou ninguém compartilhou'.split())]
        p=build_plan(20,caps,{'preset':'autoridade'})
        self.assertTrue(any(scene.get('variant') for scene in p['scenes']))
        self.assertTrue(all(scene.get('camera') for scene in p['scenes']))
if __name__=='__main__':unittest.main()
