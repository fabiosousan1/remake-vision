"""Testes HTTP locais: sem downloads, modelos ou renderização."""
import http.client
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1] / 'ponte-windows'
sys.path.insert(0, str(ROOT))
from instrucoes_n1 import options, validate


class InstructionsTests(unittest.TestCase):
    def test_presets_and_accents(self):
        self.assertEqual(options('cinematográfico'), options('cinematografico'))
        self.assertEqual(validate(''), validate('cinematografico'))
        self.assertIn('frases', validate('educativo; zoom, legendas por frases'))

    def test_rejects_unknown_unsupported_and_oversized(self):
        for text in ('comando inventado', 'premium, trilha sonora', 'efeitos sonoros', 'b-roll', 'tela dividida', 'x' * 2001):
            with self.subTest(text=text[:40]), self.assertRaises(ValueError):
                validate(text)


class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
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
        self.bridge.edit_state.update(running=False, finished=False, error='', output='', clips=0)

    def request(self, method, route, body=None, headers=None):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        conn.request(method, route, body, {'Origin': self.bridge.ORIGIN, **(headers or {})})
        response = conn.getresponse()
        status, content_type, data = response.status, response.getheader('Content-Type', ''), response.read()
        conn.close()
        return status, json.loads(data) if 'json' in content_type else data

    def test_origin_and_preflight(self):
        self.assertEqual(self.request('GET', '/edit-status', headers={'Origin': 'https://example.com'})[0], 403)
        self.assertEqual(self.request('OPTIONS', '/edit')[0], 204)

    def test_local_origin_and_static_interface(self):
        local = 'http://127.0.0.1:' + str(self.server.server_address[1])
        self.assertEqual(self.request('GET', '/edit-status', headers={'Origin': local})[0], 200)
        self.assertEqual(self.request('GET', '/edit-status', headers={'Origin': '', 'Sec-Fetch-Site': 'same-origin'})[0], 200)
        self.assertEqual(self.request('GET', '/edit-status', headers={'Origin': '', 'Sec-Fetch-Site': 'cross-site'})[0], 403)
        for route in ['/', '/editor-n1.js', '/referencias-n1.js', '/studio.html']:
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

    def test_drive_save_validates_names_and_preserves_existing_file(self):
        self.assertEqual(self.request('POST', '/drive-save', b'video', {'X-Video-Name': quote('../original.mp4')})[0], 400)
        headers={'X-Video-Name': 'teste.mp4'}
        self.assertEqual(self.request('POST', '/drive-save', b'original', headers)[0], 200)
        status, result = self.request('POST', '/drive-save', b'different', headers)
        self.assertEqual(status, 200)
        self.assertTrue(result['skipped'])
        self.assertEqual((self.bridge.FOLDER/'Google Drive/teste.mp4').read_bytes(), b'original')

    def test_capabilities_report_missing_dependencies(self):
        with patch.object(self.bridge.shutil, 'which', return_value=None):
            code, data = self.request('GET', '/edit-capabilities')
        self.assertEqual(code, 200)
        self.assertFalse(data['custom'])
        self.assertIn('ffmpeg', data['missing']['custom'])
        self.assertIn('cinematografico', data['presets'])

    def test_invalid_instructions_never_start_upload(self):
        existing = set(self.bridge.EDIT_FOLDER.iterdir())
        for instructions in ('trilha sonora', 'b-roll', 'comando desconhecido', 'x' * 2001):
            code, _ = self.request('POST', '/edit?engine=custom', b'fake mp4', {'Content-Type': 'video/mp4', 'X-Edit-Instructions': quote(instructions)})
            self.assertEqual(code, 422)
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
