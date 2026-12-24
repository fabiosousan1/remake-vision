import json,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ponte-windows'))
from links_sociais_n1 import identify,batch
from tarefas_sociais_n1 import SocialJobs
from referencias_sociais_n1 import public_metadata,inspect_media,provider_for


class SocialTests(unittest.TestCase):
    def test_provider_uses_source_url_instead_of_user_format_hint(self):
        for url,provider in [('https://instagram.com/reel/ABC/','yt-dlp'),('https://instagram.com/p/ABC/','gallery-dl'),('https://instagram.com/stories/user/123/','gallery-dl'),('https://tiktok.com/@user/photo/123','gallery-dl'),('https://tiktok.com/@user/video/123','yt-dlp'),('https://youtu.be/BaW_jenozKc','yt-dlp'),('https://pinterest.com/pin/123/','gallery-dl')]:
            with self.subTest(url=url):self.assertEqual(provider_for(identify(url,format='Carrosséis')),provider)

    def test_normalizes_each_platform_and_format(self):
        examples=[('https://instagram.com/reel/ABC/?igsh=tracking','Instagram','Reels'),('https://instagram.com/stories/user/123/','Instagram','Stories'),('https://www.tiktok.com/@user/photo/123','TikTok','Carrosséis'),('https://youtu.be/BaW_jenozKc?si=x','YouTube','Vídeo'),('https://br.pinterest.com/pin/123/','Pinterest','Auto')]
        for url,platform,format in examples:
            with self.subTest(url=url):
                result=identify(url);self.assertEqual((result['platform'],result['format']),(platform,format));self.assertNotIn('tracking',result['url'])

    def test_batch_deduplicates_canonical_urls_and_rejects_arbitrary_hosts(self):
        urls=['https://youtu.be/BaW_jenozKc?si=x','https://www.youtube.com/watch?v=BaW_jenozKc']
        self.assertEqual(len(batch({'items':[{'url':url} for url in urls]})),1)
        for url in ['https://instagram.com.evil.com/reel/ABC','https://127.0.0.1/video','https://user@youtube.com/watch?v=BaW_jenozKc','https://youtube.com/playlist?list=x']:
            with self.assertRaises(ValueError):identify(url)

    def test_missing_metrics_stay_unknown_and_zero_stays_zero(self):
        data=public_metadata({'title':'Teste','view_count':0,'like_count':0})
        self.assertEqual(data['views'],0);self.assertIsNone(data['comments'])

    def test_job_records_per_link_errors_and_keeps_next_item(self):
        with tempfile.TemporaryDirectory() as temporary:
            jobs=SocialJobs(temporary)
            def mock_analyze(item,root):
                if item['platform']=='Instagram':raise ValueError('login exigido')
                return {'reference':item,'observations':[]}
            with patch('tarefas_sociais_n1.analyze',side_effect=mock_analyze):
                jobs.start({'items':[{'url':'https://instagram.com/reel/ABC/'},{'url':'https://youtu.be/BaW_jenozKc'}]})
                deadline=time.monotonic()+3
                while jobs.snapshot()['running'] and time.monotonic()<deadline:time.sleep(.02)
            state=jobs.snapshot();self.assertEqual([row['status'] for row in state['items']],['unavailable','completed'])
            self.assertEqual(state['done'],2)
            restored=SocialJobs(temporary);self.assertTrue(restored.snapshot()['finished'])

    def test_real_image_sequence_preserves_order_and_does_not_invent_slide_text(self):
        import cv2,numpy as np
        with tempfile.TemporaryDirectory() as temporary:
            paths=[]
            for index,color in enumerate([(0,0,255),(255,0,0)],1):
                path=Path(temporary)/f'{index:03}.png';cv2.imwrite(str(path),np.full((60,40,3),color,dtype=np.uint8));paths.append(path)
            rows=inspect_media(paths);self.assertEqual([row['position'] for row in rows],[1,2]);self.assertEqual(rows[0]['rgb_mean'],[255,0,0]);self.assertIn('não foi transcrito',rows[0]['text_status'])

    def test_search_runs_each_theme_and_deduplicates_results(self):
        with tempfile.TemporaryDirectory() as temporary:
            jobs=SocialJobs(temporary)
            def search(query,limit):return [{'code':'YT-shared'},{'code':'YT-'+query}]
            with patch('tarefas_sociais_n1.search_youtube',side_effect=search) as mocked:
                jobs.start({'mode':'search','queries':['tema um','tema dois','tema três']})
                deadline=time.monotonic()+3
                while jobs.snapshot()['running'] and time.monotonic()<deadline:time.sleep(.02)
            self.assertEqual(mocked.call_count,3)
            self.assertEqual(len(jobs.snapshot()['results']),4)

    def test_downloaded_story_keeps_its_format_and_goal_in_local_library(self):
        import hashlib
        from biblioteca_reels_n1 import ReferenceLibrary
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary)/'AnalisesSociais'/'reference'/'media';folder.mkdir(parents=True)
            path=folder/'001.mp4';path.write_bytes(b'fixture-media')
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            report={'reference':{'format':'Stories','goal':'Vendas','url':'https://www.instagram.com/stories/teste/123/'},'observations':[{'sha256':digest}],'metadata':{'title':'Story de teste'}}
            (folder.parent/'analysis.json').write_text(json.dumps(report),encoding='utf-8')
            import biblioteca_reels_n1
            with patch.object(biblioteca_reels_n1,'probe',return_value={}):
                # O fixture isola metadados; a validação MP4 real é coberta em test_ponte.
                path.write_bytes(b'\x00\x00\x00\x18ftypmp42'+path.read_bytes())
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                report['observations']=[{'sha256':digest}]
                (folder.parent/'analysis.json').write_text(json.dumps(report),encoding='utf-8')
                row=ReferenceLibrary([temporary]).public()[0]
            self.assertEqual((row['format'],row['goal'],row['title']),('Stories','Vendas','Story de teste'))

    def test_common_router_passes_social_urls_and_goals_to_the_integrated_engine(self):
        import motor_hibrido_n1,io,contextlib
        with patch.object(sys,'argv',['motor_hibrido_n1.py','referencias','--reference','https://instagram.com/reel/ABC/','--goal','Vendas','--reference-format','Reels']),patch.object(motor_hibrido_n1,'route',return_value={'available':True}),patch.object(motor_hibrido_n1.subprocess,'run') as run,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(motor_hibrido_n1.main(),0)
            command=run.call_args.args[0];self.assertIn('--analyze',command);self.assertIn('Vendas',command);self.assertIn('https://instagram.com/reel/ABC/',command)


if __name__=='__main__':unittest.main()
