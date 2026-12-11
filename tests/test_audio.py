from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ponte-windows'))
from instrucoes_n1 import prepare,validate
from sonorizacao_n1 import audio_controls,make_music,mix_video,apply_audio,cue_plan
from midia_n1 import probe


class AudioOptionsTests(unittest.TestCase):
    def test_controls_override_text_and_keep_default_reference_palette(self):
        plan=prepare('trilha sonora','reference',1,audio={'music':False,'sfx':True,'style':'energetica'})
        opts=validate(plan['instructions'])
        self.assertIn('sfx',opts);self.assertNotIn('trilha',opts)
        plan=prepare('','reference',1,audio={'music':True,'sfx':True,'style':'energetica'})
        self.assertEqual(plan['audio'],{'music':True,'sfx':True,'style':'energetica'})
        self.assertNotIn('laranja',validate(plan['instructions']))

    def test_invalid_controls_and_multiple_styles_are_rejected(self):
        for value in ([],{}, {'music':'yes','sfx':False}, {'music':True,'sfx':False,'style':'unknown'}, {'music':True,'sfx':False,'path':'secret'}):
            with self.subTest(value=value),self.assertRaises(ValueError):audio_controls(value)
        with self.assertRaises(ValueError):validate('musica suave, musica energetica')

    def test_plain_and_natural_commands_support_sound_and_negation(self):
        self.assertIn('trilha',validate('música de fundo, efeitos sonoros'))
        plan=prepare('Analise as referências com música suave e efeitos sonoros.','reference',1)
        self.assertTrue(plan['audio']['music']);self.assertTrue(plan['audio']['sfx'])
        plan=prepare('Analise as referências sem música e sem efeitos sonoros.','reference',1)
        self.assertFalse(plan['audio']['music']);self.assertFalse(plan['audio']['sfx'])
        self.assertEqual(prepare('','reference',1)['audio'],{'music':False,'sfx':False,'style':'suave'})

    def test_sfx_follow_scene_and_element_times_and_stay_inside_clip(self):
        plan={'scenes':[{'start':0,'end':1,'items':['one','two','three']},{'start':1,'end':2.1,'items':[]}]}
        cues=cue_plan(2.1,plan)
        self.assertEqual([x['time'] for x in cues],[.04,0,.12,.24,1.04])
        self.assertTrue(all(0<=x['time']<2.1 for x in cues))


@unittest.skipUnless(shutil.which('ffmpeg'),'Requer FFmpeg')
class AudioRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name);cls.source=cls.root/'source.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=blue:s=160x240:r=10:d=4',
                        '-f','lavfi','-i','sine=frequency=220:sample_rate=48000:duration=4','-c:v','libx264','-c:a','aac','-shortest',str(cls.source)],check=True)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def samples(self,path):
        raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-vn','-ac','1','-ar','48000','-f','f32le','-'])
        return np.frombuffer(raw,dtype=np.float32)

    def video_hash(self,path):
        return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-'])

    def test_three_original_music_styles_are_non_silent_stereo_assets(self):
        for style in ('suave','energetica','cinematografica'):
            path=self.root/(style+'.wav');make_music(path,style)
            with wave.open(str(path)) as source:
                self.assertEqual(source.getnchannels(),2)
                samples=np.frombuffer(source.readframes(source.getnframes()),dtype='<i2')/32768
            self.assertGreater(float(np.std(samples)),.02)
            self.assertLessEqual(float(np.max(np.abs(samples))),.98)

    def test_music_sfx_and_combined_mixes_preserve_encoded_video_and_speech(self):
        original_hash=self.video_hash(self.source);voice=self.samples(self.source)
        for name,commands in (('music','musica suave'),('sfx','efeitos sonoros'),('both','musica energetica, efeitos sonoros')):
            out=self.root/(name+'.mp4');report=mix_video(self.source,out,commands)
            self.assertEqual(original_hash,self.video_hash(out))
            self.assertAlmostEqual(float(probe(out)['format']['duration']),4,delta=.15)
            samples=self.samples(out);length=min(len(samples),len(voice))
            self.assertLess(float(np.max(np.abs(samples))),.99)
            self.assertGreater(float(np.corrcoef(samples[:length],voice[:length])[0,1]),.85)
            self.assertGreater(float(np.std(samples[:length]-voice[:length])),.001)
            self.assertEqual(report['music'],name!='sfx');self.assertEqual(report['sfx'],name!='music')

    def test_disabled_sound_never_changes_file_and_existing_output_is_protected(self):
        before=hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.assertIsNone(apply_audio(self.source,''))
        self.assertEqual(before,hashlib.sha256(self.source.read_bytes()).hexdigest())
        with self.assertRaises(ValueError):mix_video(self.source,self.source)


if __name__=='__main__':unittest.main()
