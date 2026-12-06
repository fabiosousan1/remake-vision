import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ponte-windows'))
from midia_n1 import probe, transcribe, validate_output


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'Requer FFmpeg')
class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.root=Path(cls.temp.name)
        cls.source=cls.root/'sem_audio.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=gray:s=160x240:d=0.4','-c:v','libx264',str(cls.source)],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_no_audio_skips_transcription(self):
        self.assertEqual(transcribe(self.source),[])

    def test_invalid_container_is_rejected(self):
        invalid=self.root/'invalido.mp4';invalid.write_bytes(b'not a video')
        with self.assertRaisesRegex(ValueError,'corrompido'):probe(invalid)

    def test_existing_output_and_original_are_preserved(self):
        original=self.source.read_bytes()
        with self.assertRaises(ValueError):validate_output(self.source,self.source)
        target=self.root/'existente.mp4';target.write_bytes(b'keep')
        with self.assertRaises(ValueError):validate_output(self.source,target)
        self.assertEqual(target.read_bytes(),b'keep')
        self.assertEqual(self.source.read_bytes(),original)


if __name__=='__main__':unittest.main()
