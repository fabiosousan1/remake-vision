from pathlib import Path
import json,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ponte-windows'))
import modelo_camadas_n1 as model
import modelo_cards_n1 as old
from instrucoes_n1 import prepare,validate
from modelos_referencia_n1 import describe_plan,scene_details
from progresso_n1 import read_progress


class LayersPreviewTests(unittest.TestCase):
    def words(self):
        from modelo_infografico_n1 import template
        return [(n*4+i*.1,n*4+(i+1)*.1,w) for n,s in enumerate(template()['sourceScenes']) for i,w in enumerate(s['anchor'].split())]

    def test_controls_roundtrip_with_music_and_without_free_text(self):
        plan=prepare('cinematografico, camadas avancadas, previa de 12 segundos','reference',1,audio={'music':True,'sfx':True,'style':'suave'})
        opts=validate(plan['instructions'])
        self.assertTrue({'camadas','previa','trilha','sfx'}<=opts)
        described=describe_plan(plan,old.template()['referenceSha256'])
        self.assertEqual(described['model'],'cards-recorte-v2');self.assertEqual(described['output_kind'],'preview')

    def test_wrong_reference_does_not_silently_use_generic_render(self):
        plan=prepare('camadas avancadas','reference',1)
        with self.assertRaisesRegex(ValueError,'clara/escura'):describe_plan(plan,'a'*64)

    def test_free_text_does_not_drop_requested_layers_or_preview(self):
        plan=prepare('Analise a referencia e identifique os cortes, camadas avancadas, previa de 12 segundos','reference',1)
        self.assertTrue({'camadas','previa'}<=validate(plan['instructions']))

    def test_preview_requires_layers_and_layers_require_one_reference(self):
        for text,engine,count in [('previa de 12 segundos','reference',1),('camadas avancadas','custom',0),('camadas avancadas','reference',2)]:
            with self.subTest(text=text,engine=engine,count=count),self.assertRaises(ValueError):prepare(text,engine,count)

    def test_preview_reuses_full_speech_timing_but_cannot_overrun(self):
        full=model.build_plan(60,self.words());preview=model.build_plan(60,self.words(),preview=True)
        self.assertTrue(preview['authoredScript']);self.assertEqual(preview['duration'],12)
        self.assertEqual(preview['scenes'][0]['title'],full['scenes'][0]['title'])
        self.assertEqual(preview['scenes'][-1]['end'],12)
        self.assertTrue(all(s['end']<=12 and all(l['end']<=12 for l in s['layers']) for s in preview['scenes']))
        self.assertTrue(all(w['end']<=12 for w in preview['words']))

    def test_short_input_not_stretched_to_twelve_seconds(self):
        plan=model.build_plan(2,[(0,1,'Hortaliças')],preview=True)
        self.assertEqual(plan['duration'],2);self.assertIn('Hortaliças',plan['scenes'][0]['title'])
        self.assertNotIn('Instagram',json.dumps(plan['scenes']))

    def test_new_front_graphics_keep_user_text_and_do_not_cross_forehead(self):
        plan=model.build_plan(2,[(0,1,'1140')]);back,front=model.graphic_scripts(plan)
        self.assertIn('1140',front);self.assertNotIn(r'\pos(90,730)',front)
        self.assertNotIn(r'\pos(90,1000)',front)
        self.assertIn('E8',back)

    def test_legacy_frame_remains_and_no_preview_is_enabled_by_default(self):
        plan=old.build_plan(2,[(0,1,'Olá')]);ass=old.make_ass(plan)
        self.assertIn(r'\pos(90,730)',ass)
        self.assertNotIn('outputKind',plan)

    def test_scene_details_exposes_preview_as_preview(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'out.mp4';path.with_suffix('.modelo.json').write_text(json.dumps(model.build_plan(60,self.words(),preview=True)),'utf-8')
            result=scene_details(path)
            self.assertEqual(result['output_kind'],'preview');self.assertEqual(result['duration'],12)

    def test_progress_ignores_bad_records_and_calculates_encoded_time(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'out.log';path.write_text('N1_PROGRESS nope\nN1_PROGRESS {"phase":"compondo","percent":0,"duration":12}\nout_time_us=6000000\n','utf-8')
            result=read_progress({'running':True,'progress_log':str(path)},temp)
            self.assertEqual(result['percent'],50);self.assertEqual(result['phase'],'compondo')
            self.assertNotIn('log',result)

    def test_progress_refuses_other_folder_and_finished_job(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertIsNone(read_progress({'running':True,'progress_log':str(Path(temp).parent/'secret.log')},temp))
            self.assertIsNone(read_progress({'running':False,'progress_log':str(Path(temp)/'out.log')},temp))


if __name__=='__main__':unittest.main()
