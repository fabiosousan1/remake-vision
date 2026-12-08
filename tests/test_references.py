import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ponte-windows'))
from arquivos_edicao_n1 import AssetStore,validate_batch
from estilo_referencia_n1 import analyze_reference,analyze_references


@unittest.skipUnless(shutil.which('ffmpeg'),'Requer FFmpeg')
class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)
        for name,color in [('red','red'),('blue','blue')]:
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i',f'color=c={color}:s=160x240:r=10:d=2',
                            '-c:v','libx264',str(cls.root/(name+'.mp4'))],check=True)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def setUp(self):
        self.uploads=tempfile.TemporaryDirectory();self.addCleanup(self.uploads.cleanup)
        self.store=AssetStore(self.uploads.name)

    def upload(self,role='video',name='video.mp4'):
        data=(self.root/'red.mp4').read_bytes()
        return self.store.receive(io.BytesIO(data),len(data),role,name)

    def test_actual_reference_colors_are_measured(self):
        red=analyze_reference(self.root/'red.mp4');blue=analyze_reference(self.root/'blue.mp4')
        self.assertNotEqual(red['destaque'],blue['destaque'])
        self.assertGreater(int(red['destaque'][:2],16),int(red['destaque'][4:],16))
        self.assertGreater(int(blue['destaque'][4:],16),int(blue['destaque'][:2],16))
        self.assertGreater(red['amostras'],1)

    def test_multiple_references_all_appear_in_profile(self):
        profile=analyze_references([self.root/'red.mp4',self.root/'blue.mp4'])
        self.assertEqual(len(profile['referencias']),2)
        self.assertTrue(1.5<=profile['ritmo']<=6)
        self.assertEqual(profile['destaque'],profile['referencias'][0]['destaque'])

    def test_upload_roundtrip_does_not_use_client_name_as_path(self):
        asset=self.upload(name='../nao_e_um_caminho.mp4')
        actual=self.store.get(asset['id'],'video')
        self.assertEqual(actual['path'].parent,Path(self.uploads.name))
        self.assertEqual(actual['path'].name,asset['id']+'.mp4')
        self.assertEqual(actual['size'],(self.root/'red.mp4').stat().st_size)

    def test_truncated_and_corrupt_uploads_are_removed(self):
        for content,length in [(b'fake',4),((self.root/'red.mp4').read_bytes()[:10],999)]:
            with self.subTest(length=length),self.assertRaises(ValueError):
                self.store.receive(io.BytesIO(content),length,'reference','teste.mp4')
        self.assertEqual(list(Path(self.uploads.name).iterdir()),[])

    def test_tokens_cannot_access_arbitrary_paths(self):
        for token in ['../original','x'*32,'',None]:
            with self.subTest(token=token),self.assertRaises(ValueError):self.store.get(token,'video')

    def test_batch_rejects_missing_reference_wrong_roles_and_unsupported_commands(self):
        video=self.upload();reference=self.upload('reference')
        valid={'videos':[video['id']],'references':[reference['id']],'engine':'reference','instructions':''}
        self.assertEqual(validate_batch(valid,self.store)['videos'][0]['id'],video['id'])
        self.assertEqual(validate_batch({**valid,'engine':'professional'},self.store)['engine'],'professional')
        with self.assertRaises(ValueError):validate_batch({**valid,'engine':'professional','references':[]},self.store)
        for modified in [{'references':[]},{'references':[video['id']]},{'instructions':'trilha sonora'},
                         {'videos':[video['id']]*31},{'references':[reference['id']]*11},
                         {'videos':[video['id'],video['id']]},{'engine':'basic'}]:
            with self.subTest(modified=modified),self.assertRaises(ValueError):validate_batch({**valid,**modified},self.store)

    def test_asset_cleanup_preserves_original_source(self):
        original=(self.root/'red.mp4').read_bytes();asset=self.upload()
        self.store.remove(asset['id'])
        self.assertEqual((self.root/'red.mp4').read_bytes(),original)
        with self.assertRaises(ValueError):self.store.get(asset['id'],'video')


if __name__=='__main__':unittest.main()
