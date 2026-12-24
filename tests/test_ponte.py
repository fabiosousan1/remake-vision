"""Testes HTTP locais: sem downloads, modelos ou renderização."""
import http.client
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import subprocess
import time
import unittest
from unittest.mock import patch
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1] / 'ponte-windows'
sys.path.insert(0, str(ROOT))
from instrucoes_n1 import options, validate,prepare,MAX_INSTRUCTIONS


class InstructionsTests(unittest.TestCase):
    def test_presets_and_accents(self):
        self.assertEqual(options('cinematográfico'), options('cinematografico'))
        self.assertEqual(validate(''), validate('cinematografico'))
        self.assertIn('frases', validate('educativo; zoom, legendas por frases'))

    def test_rejects_unknown_unsupported_and_oversized(self):
        for text in ('comando inventado', 'premium, b-roll', 'b-roll', 'tela dividida', 'x' * (MAX_INSTRUCTIONS+1)):
            with self.subTest(text=text[:40]), self.assertRaises(ValueError):
                validate(text)

    def test_reference_analysis_intent_becomes_explicit_supported_plan(self):
        request='Analise todos os vídeos de referência fornecidos e identifique os padrões de cortes, zoom e legendas.'
        plan=prepare(request,'reference',1)
        self.assertEqual(plan['request_type'],'reference_intent');self.assertEqual(plan['original_text'],request)
        self.assertIn('zoom',validate(plan['instructions']));self.assertIn('não copia os cortes',' '.join(plan['warnings']))
        with self.assertRaisesRegex(ValueError,'Selecione'):prepare(request,'custom',0)
        self.assertEqual(prepare(request,'custom',2)['engine'],'reference')

    def test_plan_preserves_negations_and_does_not_claim_unsupported_effects(self):
        plan=prepare('Analise as referências sem zoom, sem transições e sem trilha sonora.','reference',1)
        self.assertFalse(validate(plan['instructions'])&{'zoom','cinema','transicoes'})
        with self.assertRaisesRegex(ValueError,'recursos sem integração'):prepare('Analise as referências e adicione efeitos 3D.','reference',1)
        with self.assertRaisesRegex(ValueError,'Captação'):prepare('COMANDO DE ANÁLISE MAGNÉTICA N1: pesquise https://instagram.com/reel/ABC/','reference',1)


class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.fixture=Path(cls.temp.name)/'fixture.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=orange:s=160x240:d=1','-c:v','libx264',str(cls.fixture)],check=True)
        spec = importlib.util.spec_from_file_location('ponte_test', ROOT / 'ponte_n1.py')
        cls.bridge = importlib.util.module_from_spec(spec)
        with patch.object(Path, 'home', return_value=Path(cls.temp.name)):
            spec.loader.exec_module(cls.bridge)
        cls.server = cls.bridge.ThreadingHTTPServer(('127.0.0.1', 0), cls.bridge.EditorHandler)
        cls.server.daemon_threads = False
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()
        cls.temp.cleanup()

    def setUp(self):
        self.bridge.edit_state.update(running=False, finished=False, error='', output='', clips=0,items=[])

    def request(self, method, route, body=None, headers=None):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        conn.request(method, route, body, {'Origin': self.bridge.ORIGIN, 'Referer': self.bridge.ORIGIN+'/remake-vision/', 'X-Vision-Pairing': self.bridge.PAIRING_CODE, **(headers or {})})
        response = conn.getresponse()
        status, content_type, data = response.status, response.getheader('Content-Type', ''), response.read()
        conn.close()
        return status, json.loads(data) if 'json' in content_type else data

    def test_origin_and_preflight(self):
        self.assertEqual(self.request('GET', '/edit-status', headers={'Origin': 'https://example.com'})[0], 403)
        self.assertEqual(self.request('OPTIONS', '/edit')[0], 204)

    def test_status_minimal_and_sensitive_routes_require_pairing(self):
        unpaired={'X-Vision-Pairing':''}
        code,data=self.request('GET','/status',headers=unpaired)
        self.assertEqual(code,200);self.assertTrue(data['pairing_required']);self.assertFalse(data['paired'])
        for key in ('folder','running','done','total','errors','current','finished'):
            self.assertNotIn(key,data)
        for method,route,body,headers in [
            ('GET','/edit-status',None,{}),('GET','/edit-capabilities',None,{}),
            ('GET','/reference-library',None,{}),('GET','/reference-jobs',None,{}),
            ('GET','/edit-result',None,{}),('GET','/edit-artifact?kind=srt',None,{}),
            ('POST','/download',b'{}',{'Content-Type':'application/json'}),
            ('POST','/edit-plan',b'{}',{'Content-Type':'application/json'}),
            ('POST','/drive-save',b'x',{'X-Video-Name':'x.mp4','Content-Type':'video/mp4'}),
        ]:
            with self.subTest(route=route):
                code,data=self.request(method,route,body,{**unpaired,**headers})
                self.assertEqual(code,401);self.assertTrue(data['pairing_required'])
        code,data=self.request('GET','/status')
        self.assertEqual(code,200);self.assertTrue(data['paired']);self.assertFalse(data['pairing_required'])

    def test_github_origin_restricted_to_official_path_when_referer_present(self):
        self.assertEqual(self.request('GET','/edit-status',headers={'Referer':self.bridge.ORIGIN+'/outro-projeto/'})[0],403)
        self.assertEqual(self.request('GET','/edit-status',headers={'Referer':self.bridge.ORIGIN+'/remake-vision/'})[0],200)
        # Sem Referer, o pareamento continua sendo a barreira das rotas sensíveis.
        self.assertEqual(self.request('GET','/edit-status',headers={'Referer':'','X-Vision-Pairing':''})[0],401)

    def test_local_origin_and_static_interface(self):
        local = 'http://127.0.0.1:' + str(self.server.server_address[1])
        self.assertEqual(self.request('GET', '/edit-status', headers={'Origin': local})[0], 200)
        self.assertEqual(self.request('GET', '/edit-status', headers={'Origin': '', 'Sec-Fetch-Site': 'same-origin'})[0], 200)
        self.assertEqual(self.request('GET', '/edit-status', headers={'Origin': '', 'Sec-Fetch-Site': 'cross-site'})[0], 403)
        for route in ['/', '/editor-n1.js', '/referencias-n1.js', '/studio.html', '/privacy.html', '/terms.html']:
            self.assertEqual(self.request('GET', route)[0], 200)
        self.assertEqual(self.request('GET', '/../README.md')[0], 404)

    def test_recover_saved_result_and_interrupted_job(self):
        target = self.bridge.EDIT_FOLDER / 'recover.mp4'
        target.write_bytes(b'video')
        self.bridge.edit_state.update(output=str(target), finished=True, job_id='recover')
        self.bridge.save_edit_state()
        self.bridge.edit_state.update(output='', finished=False)
        self.bridge.restore_edit_state()
        self.assertEqual(self.bridge.edit_state['output'], str(target))
        self.bridge.edit_state.update(running=True)
        self.bridge.save_edit_state()
        self.bridge.restore_edit_state()
        self.assertFalse(self.bridge.edit_state['running'])
        self.assertIn('encerrada', self.bridge.edit_state['error'])

    def test_drive_save_validates_mp4_names_and_preserves_existing_file(self):
        content=self.fixture.read_bytes()
        self.assertEqual(self.request('POST', '/drive-save', content, {'X-Video-Name': quote('../original.mp4'),'Content-Type':'video/mp4'})[0], 400)
        self.assertEqual(self.request('POST', '/drive-save', b'not a video', {'X-Video-Name':'invalido.mp4','Content-Type':'video/mp4'})[0], 400)
        self.assertEqual(self.request('POST', '/drive-save', content, {'X-Video-Name':'video.txt','Content-Type':'video/mp4'})[0], 400)
        headers={'X-Video-Name': 'teste.mp4','Content-Type':'video/mp4'}
        code,result=self.request('POST', '/drive-save', content, headers)
        self.assertEqual(code, 200);self.assertFalse(result['skipped']);self.assertNotIn('file',result)
        status, result = self.request('POST', '/drive-save', content+b'extra', headers)
        self.assertEqual(status, 200)
        self.assertTrue(result['skipped'])
        self.assertEqual((self.bridge.FOLDER/'Google Drive/teste.mp4').read_bytes(), content)

    def test_capabilities_report_missing_dependencies(self):
        with patch.object(self.bridge.shutil, 'which', return_value=None):
            code, data = self.request('GET', '/edit-capabilities')
        self.assertEqual(code, 200)
        self.assertFalse(data['custom'])
        self.assertIn('ffmpeg', data['missing']['custom'])
        self.assertIn('cinematografico', data['presets'])

    def test_reference_catalog_deduplicates_and_streams_ranges(self):
        folder=self.bridge.FOLDER/'REELS'/'Reels autoridade'
        folder.mkdir(parents=True,exist_ok=True)
        content=self.fixture.read_bytes()
        (folder/'exemplo.mp4').write_bytes(content)
        (folder/'pinterest_quebrado.mp4').write_bytes(b'not a video')
        (folder/'vazio.mp4').write_bytes(b'')
        duplicate=self.bridge.DATA_DIR/'videos de referencias'
        duplicate.mkdir(parents=True,exist_ok=True)
        (duplicate/'copia.mp4').write_bytes(content)
        isolated=patch.object(self.bridge,'reference_library',self.bridge.ReferenceLibrary([folder.parent,duplicate]))
        isolated.start();self.addCleanup(isolated.stop)
        status,data=self.request('GET','/reference-library')
        self.assertEqual(status,200)
        self.assertEqual(len(data['videos']),1)
        row=data['videos'][0]
        self.assertEqual(row['goal'],'Autoridade')
        self.assertNotIn('path',row)
        self.assertEqual(row['title'],'Referência de Reel 1')
        self.assertIn('media_token=',row['url'])
        self.assertEqual(self.request('GET',row['url'].split('?')[0],headers={'X-Vision-Pairing':''})[0],401)
        self.assertEqual(self.request('GET',row['url'],headers={'X-Vision-Pairing':'','Range':'bytes=0-31'})[0],206)
        library=self.bridge.ReferenceLibrary([duplicate])
        library.labels[row['id']]={'goal':'Vendas','title':'Demonstração com CTA'}
        classified=library.public()[0]
        self.assertEqual(classified['goal'],'Vendas')
        self.assertEqual(classified['title'],'Demonstração com CTA')
        code,body=self.request('GET',row['url'],headers={'Range':'bytes=0-31'})
        self.assertEqual(code,206)
        self.assertEqual(body,content[:32])
        self.assertEqual(self.request('GET',row['url'],headers={'Range':'bytes=-16'})[1],content[-16:])
        for value in ('bytes=99999999-','bytes=10-2','bytes=abc','bytes=-0'):
            self.assertEqual(self.request('GET',row['url'],headers={'Range':value})[0],416)
        self.assertEqual(self.request('GET','/reference-library/../README.md')[0],404)
        self.assertEqual(self.request('GET','/reference-library',headers={'Origin':'https://example.com'})[0],403)
        (folder/'exemplo.mp4').unlink();(duplicate/'copia.mp4').unlink()

    def test_reviewed_renditions_share_one_card_without_deleting_sources(self):
        folder=Path(self.temp.name)/'renditions';folder.mkdir(exist_ok=True)
        first=folder/'english.mp4';preferred=folder/'portugues.mp4'
        first.write_bytes(self.fixture.read_bytes());preferred.write_bytes(self.fixture.read_bytes()+b'rendition')
        first_hash=hashlib.sha256(first.read_bytes()).hexdigest();preferred_hash=hashlib.sha256(preferred.read_bytes()).hexdigest()
        library=self.bridge.ReferenceLibrary([folder])
        library.labels={first_hash:{'duplicateOf':preferred_hash},preferred_hash:{'title':'Português','goal':'Vendas'}}
        rows=library.public()
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['id'],preferred_hash)
        self.assertEqual(rows[0]['duplicate_key'],preferred_hash)
        self.assertEqual(library.find(first_hash),first.resolve())
        self.assertTrue(first.is_file() and preferred.is_file())
        preferred.unlink()
        self.assertEqual(library.public()[0]['id'],first_hash)

    def test_social_routes_validate_and_report_each_reference(self):
        from tarefas_sociais_n1 import SocialJobs
        jobs=SocialJobs(Path(self.temp.name)/'social-api')
        with patch.object(self.bridge,'social_jobs',jobs),patch('tarefas_sociais_n1.analyze',side_effect=ValueError('Conteúdo com login')):
            headers={'Content-Type':'application/json'}
            self.assertEqual(self.request('GET','/reference-jobs',headers={'Origin':'https://example.com'})[0],403)
            self.assertEqual(self.request('POST','/reference-jobs',json.dumps({'items':[{'url':'https://127.0.0.1/secret'}]}).encode(),headers)[0],400)
            self.assertEqual(self.request('POST','/reference-jobs',json.dumps({'mode':'search','query':'x'}).encode(),headers)[0],400)
            code,data=self.request('POST','/reference-jobs',json.dumps({'items':[{'url':'https://instagram.com/reel/ABC/','format':'Reels','goal':'Autoridade'}]}).encode(),headers)
            self.assertEqual(code,202)
            deadline=time.monotonic()+3
            while jobs.snapshot()['running'] and time.monotonic()<deadline:time.sleep(.02)
            code,data=self.request('GET','/reference-jobs');self.assertEqual(code,200)
            self.assertEqual(data['items'][0]['status'],'unavailable')
            self.assertIn('login',data['items'][0]['error'])

    def test_edit_plan_preflights_without_starting_render_or_upload(self):
        headers={'Content-Type':'application/json'}
        payload={'engine':'reference','reference_count':1,'instructions':'Analise todos os vídeos de referência e identifique os padrões de cortes.'}
        code,data=self.request('POST','/edit-plan',json.dumps(payload).encode(),headers)
        self.assertEqual(code,200);self.assertEqual(data['request_type'],'reference_intent');self.assertFalse(self.bridge.edit_state['running'])
        self.assertEqual(self.request('POST','/edit-plan',json.dumps({**payload,'reference_count':0}).encode(),headers)[0],422)
        self.assertEqual(self.request('POST','/edit-plan',json.dumps(payload).encode(),{**headers,'Origin':'https://example.com'})[0],403)

    def test_invalid_instructions_never_start_upload(self):
        existing = set(self.bridge.EDIT_FOLDER.iterdir())
        for instructions in ('tela dividida', 'b-roll', 'comando desconhecido', 'x' * (MAX_INSTRUCTIONS+1)):
            code, _ = self.request('POST', '/edit?engine=custom', b'fake mp4', {'Content-Type': 'video/mp4', 'X-Edit-Instructions': quote(instructions)})
            self.assertEqual(code, 431 if len(quote(instructions)) > 65536 else 422)
            self.assertFalse(self.bridge.edit_state['running'])
        self.assertEqual(set(self.bridge.EDIT_FOLDER.iterdir()), existing)

    def test_missing_engine_is_rejected_before_upload(self):
        caps = {'custom': False, 'missing': {'custom': ['fonttools']}}
        with patch.object(self.bridge, 'edit_capabilities', return_value=caps):
            code, data = self.request('POST', '/edit?engine=custom', b'fake mp4', {'Content-Type': 'video/mp4'})
        self.assertEqual(code, 503)
        self.assertIn('fonttools', data['error'])
        self.assertFalse(self.bridge.edit_state['running'])

    def test_worker_rejects_corrupt_video_and_preserves_previous_results(self):
        source=self.bridge.EDIT_FOLDER/'invalid-upload.mp4';source.write_bytes(b'not video')
        previous=self.bridge.EDIT_FOLDER/'previous-result.mp4';previous.write_bytes(b'preserve')
        self.bridge.edit_worker(source,'basic')
        self.assertTrue(self.bridge.edit_state['finished'])
        self.assertFalse(self.bridge.edit_state['running'])
        self.assertIn('corrompido',self.bridge.edit_state['error'])
        self.assertFalse(source.exists())
        self.assertEqual(previous.read_bytes(),b'preserve')

    def test_reference_batch_continues_after_one_failure_and_serves_each_result(self):
        def upload(role,name):
            code,data=self.request('POST','/edit-assets?role='+role,self.fixture.read_bytes(),{'Content-Type':'video/mp4','X-Video-Name':name})
            self.assertEqual(code,201);return data['id']
        references=[upload('reference','referencia.mp4')]
        videos=[upload('video','falha.mp4'),upload('video','sucesso.mp4')]
        calls=[]
        def render(source,target,engine,instructions,refs,profile):
            calls.append((engine,len(refs),json.loads(Path(profile).read_text(encoding='utf-8'))))
            if len(calls)==1:raise RuntimeError('Falha isolada de teste')
            target.write_bytes(self.fixture.read_bytes());return target.with_suffix('.log')
        payload={'videos':videos,'references':references,'engine':'reference','instructions':'premium'}
        with patch.object(self.bridge,'render_edit',side_effect=render):
            code,_=self.request('POST','/edit-batch',json.dumps(payload),{'Content-Type':'application/json'})
            self.assertEqual(code,202)
            deadline=time.monotonic()+8
            while time.monotonic()<deadline:
                state=self.request('GET','/edit-status')[1]
                if state['finished']:break
                time.sleep(.02)
            self.assertTrue(state['finished'])
        self.assertEqual(state['completed'],1)
        self.assertEqual([item['status'] for item in state['items']],['error','completed'])
        self.assertEqual(state['reference_count'],1)
        self.assertEqual(calls[0][0],'reference');self.assertEqual(calls[0][1],1)
        self.assertEqual(calls[0][2]['referencias'][0]['arquivo'],'referencia.mp4')
        self.assertEqual(self.request('GET','/edit-result?item=0')[0],404)
        self.assertEqual(self.request('GET','/edit-result?item=1'),(200,self.fixture.read_bytes()))
        self.bridge.restore_edit_state()
        self.assertEqual(self.bridge.edit_state['completed'],1)

    def test_missing_reference_is_rejected_and_staged_upload_can_be_discarded(self):
        code,asset=self.request('POST','/edit-assets?role=video',self.fixture.read_bytes(),{'Content-Type':'video/mp4','X-Video-Name':'teste.mp4'})
        self.assertEqual(code,201)
        payload={'videos':[asset['id']],'references':[],'engine':'reference'}
        self.assertEqual(self.request('POST','/edit-batch',json.dumps(payload),{'Content-Type':'application/json'})[0],422)
        self.assertFalse(self.bridge.edit_state['running'])
        self.assertEqual(self.request('POST','/edit-assets/discard',json.dumps({'ids':[asset['id']]}),{'Content-Type':'application/json'})[0],200)
        with self.assertRaises(ValueError):self.bridge.asset_store.get(asset['id'],'video')

    def test_busy_and_invalid_uploads(self):
        with patch.object(self.bridge, 'edit_capabilities', return_value={'basic': True}):
            self.assertEqual(self.request('POST', '/edit', b'a', {'Content-Type': 'text/plain'})[0], 415)
            self.assertEqual(self.request('POST', '/edit', b'', {'Content-Type': 'video/mp4'})[0], 413)
            self.bridge.edit_state['running'] = True
            self.assertEqual(self.request('POST', '/edit', b'a', {'Content-Type': 'video/mp4'})[0], 409)

    def test_custom_upload_passes_decoded_instructions_and_serves_result(self):
        finished = threading.Event()
        received = []

        def fake_worker(source, engine, instructions):
            received.append((source.read_bytes(), engine, instructions))
            source.unlink()
            target = self.bridge.EDIT_FOLDER / 'test-result.mp4'
            target.write_bytes(b'test-result-bytes')
            with self.bridge.edit_lock:
                self.bridge.edit_state.update(running=False, finished=True, output=str(target))
            finished.set()

        with patch.object(self.bridge, 'edit_capabilities', return_value={'custom': True}), patch.object(self.bridge, 'edit_worker', side_effect=fake_worker):
            code, _ = self.request('POST', '/edit?engine=custom', b'uploaded-bytes', {'Content-Type': 'video/mp4', 'X-Edit-Instructions': quote('cinematográfico, zoom')})
            self.assertEqual(code, 202)
            self.assertTrue(finished.wait(3))
        self.assertEqual(received, [(b'uploaded-bytes', 'custom', 'cinematográfico, zoom')])
        self.assertTrue(self.request('GET', '/edit-status')[1]['finished'])
        self.assertEqual(self.request('GET', '/edit-result'), (200, b'test-result-bytes'))


if __name__ == '__main__':
    unittest.main()
