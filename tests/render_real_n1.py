"""Teste real dos motores pela API. Requer ponte local e MP4 com fala."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('video', type=Path)
    parser.add_argument('--url', default='http://127.0.0.1:8765')
    parser.add_argument('--output', type=Path, default=Path('.artifacts/validacao_n1'))
    parser.add_argument('--engines',nargs='+',choices=['basic','custom','remotion'],default=['basic','custom','remotion'])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    original_hash = hashlib.sha256(args.video.read_bytes()).hexdigest()

    def request(route, body=None, headers=None):
        req = urllib.request.Request(args.url + route, data=body, headers={'Origin': args.url, **(headers or {})})
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.load(response)

    capabilities = request('/edit-capabilities')
    results_file=args.output/'render-results.json'
    results = json.loads(results_file.read_text(encoding='utf-8')) if results_file.is_file() else []
    for engine in args.engines:
        if not capabilities.get(engine):
            raise RuntimeError('Motor indisponível: ' + engine + ': ' + str(capabilities.get('missing')))
        start = time.monotonic()
        print('INICIANDO ' + engine, flush=True)
        route = '/edit' if engine == 'basic' else '/edit?engine=' + engine
        request(route, args.video.read_bytes(), {'Content-Type': 'video/mp4', 'X-Edit-Instructions': 'premium' if engine == 'custom' else ''})
        # O segundo envio deve ser recusado enquanto o primeiro renderiza.
        try:
            request(route, b'not-another-video', {'Content-Type': 'video/mp4'})
            raise AssertionError('Reenvio simultâneo aceito')
        except urllib.error.HTTPError as error:
            assert error.code == 409, error.code
        while True:
            state = request('/edit-status')
            if state.get('finished'):
                break
            if time.monotonic() - start > 600:
                raise TimeoutError(engine)
            time.sleep(1)
        if state.get('error'):
            raise RuntimeError(engine + ': ' + state['error'] + '; log: ' + str(state.get('log')))
        target = args.output / ('resultado_' + engine + '.mp4')
        req = urllib.request.Request(args.url + '/edit-result', headers={'Origin': args.url})
        with urllib.request.urlopen(req, timeout=60) as response:
            assert response.headers.get_content_type() == 'video/mp4'
            target.write_bytes(response.read())
        metadata = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(target)]))
        video = next(stream for stream in metadata['streams'] if stream['codec_type'] == 'video')
        audio = next(stream for stream in metadata['streams'] if stream['codec_type'] == 'audio')
        assert (video['width'],video['height']) == (1080,1920)
        assert video['pix_fmt'] == 'yuv420p'
        assert float(metadata['format']['duration']) > 3
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)
        frame=args.output/('quadro_'+engine+'.png')
        if not frame.exists():
            subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-ss','2','-i',str(target),'-frames:v','1',str(frame)],check=True)
        result = {'engine':engine,'seconds':round(time.monotonic()-start,1),'bytes':target.stat().st_size,
                  'width':video['width'],'height':video['height'],'duration':float(metadata['format']['duration']),
                  'audio':audio['codec_name'],'pix_fmt':video['pix_fmt'],'path':str(target.resolve()),'job_id':state.get('job_id')}
        results=[row for row in results if row['engine']!=engine]+[result]
        (args.output/'render-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
        print('APROVADO ' + json.dumps(result,ensure_ascii=False),flush=True)
    assert hashlib.sha256(args.video.read_bytes()).hexdigest() == original_hash
    print('TODOS OS MOTORES APROVADOS; original preservado.',flush=True)


if __name__ == '__main__':
    main()
