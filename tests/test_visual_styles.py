from pathlib import Path
import re,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ponte-windows'))
from estilos_visuais_n1 import configuration,catalog
from instrucoes_n1 import prepare,validate
from modelo_camadas_n1 import build_plan,graphic_scripts
from modelos_referencia_n1 import describe_plan
from modelo_cards_n1 import template


class VisualStyleTests(unittest.TestCase):
    def plan(self,commands=''):
        return build_plan(3,[(0,.5,'Seu'),(.5,1,'conteúdo'),(1,1.5,'merece'),(1.5,2,'atenção.')],commands)

    def test_catalog_contains_only_rendered_styles_and_one_compatible_model(self):
        data=catalog();self.assertEqual({x['id'] for x in data['captions']},{'destaque','pop','caixa','discreta'})
        self.assertEqual(data['supported_models'],['cards-recorte-v2'])

    def test_legacy_default_is_highlight_and_uses_existing_motion(self):
        plan=self.plan('cinematografico')
        self.assertEqual(plan['visual']['caption'],'destaque');self.assertEqual(plan['visual']['entry_duration'],.35)
        self.assertEqual(plan['scenes'][0]['layers'][2]['animation']['offsetY'],30)

    def test_pop_is_one_word_per_event_and_has_scaled_entrance(self):
        _,ass=graphic_scripts(self.plan('camadas avancadas, legendas pop, movimento dinamico'))
        events=[line for line in ass.splitlines() if line.startswith('Dialogue: 8,')]
        self.assertEqual(len(events),4);self.assertIn(r'\fscx112',events[0]);self.assertNotIn('conteúdo',events[0])

    def test_box_style_uses_real_ass_opaque_box(self):
        _,ass=graphic_scripts(self.plan('camadas avancadas, legendas caixa'))
        self.assertIn('Style: CaptionBox,',ass);self.assertIn(',CaptionBox,,',ass)

    def test_subtle_renders_a_phrase_without_word_flashes(self):
        _,ass=graphic_scripts(self.plan('camadas avancadas, legendas discretas'))
        events=[line for line in ass.splitlines() if line.startswith('Dialogue: 8,')]
        self.assertEqual(len(events),1);self.assertIn(r'\fs44',events[0]);self.assertIn('Seu conteúdo merece atenção.',events[0])

    def test_motion_off_removes_all_time_dependent_ass_animation(self):
        plan=self.plan('camadas avancadas, legendas pop, sem movimento')
        _,ass=graphic_scripts(plan)
        self.assertFalse(plan['features']['motion']);self.assertEqual(plan['visual']['presenter_offset'],0)
        for tag in (r'\t(',r'\move(',r'\fad('):self.assertNotIn(tag,ass)

    def test_conflicting_styles_are_rejected_in_commands_and_natural_text(self):
        for text in ['camadas avancadas, legendas pop, legendas caixa','Analise a referencia com legendas pop, legendas caixa, camadas avancadas','camadas avancadas, movimento suave, sem movimento']:
            with self.subTest(text=text),self.assertRaises(ValueError):prepare(text,'reference',1)

    def test_controls_survive_audio_canonicalization_and_free_text(self):
        result=prepare('Analise a referencia, camadas avancadas, legendas caixa, movimento suave','reference',1,audio={'music':True,'sfx':True,'style':'suave'})
        self.assertTrue({'caption_box','move_soft','trilha','sfx'}<=validate(result['instructions']))
        plan=describe_plan(result,template()['referenceSha256'])
        self.assertEqual(plan['visual']['caption'],'caixa');self.assertEqual(plan['visual']['motion'],'suave')

    def test_visual_style_is_not_silently_accepted_in_unsupported_mode(self):
        with self.assertRaisesRegex(ValueError,'Camadas'):prepare('legendas pop','reference',1)

    def test_explicit_controls_override_text_and_are_preserved_with_audio(self):
        plan=prepare('camadas avancadas, legendas pop','reference',1,audio={'music':True,'sfx':False,'style':'suave'},visual={'caption':'caixa','motion':'nenhum'})
        opts=validate(plan['instructions']);self.assertIn('caption_box',opts);self.assertNotIn('caption_pop',opts);self.assertIn('move_off',opts)

    def test_controls_reject_unknown_fields_or_non_string_values(self):
        for controls in ({'caption':[],'motion':'suave'},{'caption':'pop','motion':True},{'caption':'pop','motion':'suave','script':'anything'}):
            with self.subTest(controls=controls),self.assertRaises(ValueError):prepare('camadas avancadas','reference',1,visual=controls)

    def test_word_groups_do_not_cross_scene_boundaries(self):
        from legendas_visuais_n1 import groups_for
        plan=self.plan('camadas avancadas');plan['scenes']=[{'start':0,'end':1},{'start':1,'end':3}]
        groups=groups_for(plan)
        self.assertEqual([len(g) for g in groups],[2,2])


if __name__=='__main__':unittest.main()
