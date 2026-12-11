from pathlib import Path
import hashlib,json,sys,tempfile,unittest
from unittest.mock import patch
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ponte-windows'))
import modelo_cards_n1 as model
import modelo_infografico_n1 as blue


class CardsTests(unittest.TestCase):
    def words(self):
        words=[]
        for n,s in enumerate(blue.template()['sourceScenes']):
            for i,w in enumerate(s['anchor'].split()):words.append((n*4+i*.1,n*4+(i+1)*.1,w))
        return words

    def test_authored_speech_uses_white_dark_circle_card_and_full_scenes(self):
        plan=model.build_plan(60,self.words())
        self.assertTrue(plan['authoredScript']);self.assertEqual(plan['compositionId'],'N1ReferenceCards')
        self.assertEqual(len(plan['scenes']),14);self.assertEqual(plan['scenes'][0]['start'],0);self.assertEqual(plan['scenes'][-1]['end'],60)
        self.assertEqual([s['layout'] for s in plan['scenes']],model.template()['layouts'])
        for a,b in zip(plan['scenes'],plan['scenes'][1:]):self.assertEqual(a['end'],b['start'])
        self.assertTrue(all(s['layers'] for s in plan['scenes']))

    def test_other_subject_only_gets_its_own_excerpt(self):
        plan=model.build_plan(9,[(0,1,'Jardinagem'),(3,4,'hortaliças')])
        self.assertFalse(plan['authoredScript'])
        text=' '.join(s['title'] for s in plan['scenes'])
        self.assertIn('Jardinagem',text);self.assertNotIn('Instagram',text)
        self.assertTrue(all(s['layout'] in ('card-light','bubble-dark-right','bubble-light-left') for s in plan['scenes']))

    def test_registry_verifies_first_reference_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);actual=root/'renamed.mp4';wrong=root/'SnapInsta.mp4'
            actual.write_bytes(b'actual');wrong.write_bytes(b'wrong')
            data=model.template();data['referenceSha256']=hashlib.sha256(actual.read_bytes()).hexdigest()
            registry=root/'template.json';registry.write_text(json.dumps(data),'utf-8')
            with patch.object(model,'TEMPLATE',registry):
                self.assertIsNotNone(model.matched_model([actual,wrong]));self.assertIsNone(model.matched_model([wrong,actual]))

    def test_masks_have_transparent_corners_and_opaque_face_center(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);model.masks(root,.5)
            for name in ('card','circle'):
                mask=cv2.imread(str(root/(name+'.png')),cv2.IMREAD_GRAYSCALE)
                self.assertEqual(int(mask[0,0]),0);self.assertEqual(int(mask[mask.shape[0]//2,mask.shape[1]//2]),255)

    def test_cards_route_precedes_generic_renderer(self):
        import edicao_referencia_n1
        with patch.object(edicao_referencia_n1,'validate_output',return_value=(Path('source'),Path('output'))), \
             patch.object(blue,'matched_model',return_value=None), \
             patch.object(model,'matched_model',return_value={'id':'cards'}), \
             patch.object(model,'edit',return_value={'scenes':14}) as render:
            self.assertEqual(edicao_referencia_n1.edit('source',['ref'],'output'),{'scenes':14});render.assert_called_once()

    def test_preflight_runtime_and_result_expose_real_scene_plan(self):
        from instrucoes_n1 import prepare
        from modelos_referencia_n1 import describe_plan,public_models,scene_details,annotate_profile
        sha=model.template()['referenceSha256'];plan=describe_plan(prepare('','reference',1),sha)
        self.assertEqual(plan['model'],model.template()['id'])
        available=next(m for m in public_models(True,False) if m['id']==plan['model'])
        self.assertTrue(available['available']);self.assertEqual(available['runtime'],'ffmpeg')
        profile=annotate_profile({'referencias':[{'sha256':sha}]},'reference')
        self.assertEqual(profile['scene_model']['id'],plan['model'])
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'video.mp4';out.with_suffix('.modelo.json').write_text(json.dumps(model.build_plan(60,self.words())),'utf-8')
            self.assertEqual(len(scene_details(out)['scenes']),14)


if __name__=='__main__':unittest.main()
