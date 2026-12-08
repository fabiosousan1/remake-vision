"""Render real em lote pela API; nenhuma transcrição ou referência é simulada."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import urllib.request
from urllib.parse import quote


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',default='http://127.0.0.1:8878')
    parser.add_argument('--video',action='append',type=Path,required=True)
    parser.add_argument('--reference',action='append',type=Path,required=True)
    parser.add_argument('--engine',choices=['reference','professional'],default='reference')
    parser.add_argument('--instructions',default='')
    parser.add_argument('--output',type=Path,default=Path('.artifacts/referencias'))
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    def request(route,body=None,headers=None):
        req=urllib.request.Request(args.url+route,data=body,headers={'Origin':args.url,**(headers or {})})
        with urllib.request.urlopen(req,timeout=90) as response:return json.load(response)
    capabilities=request('/edit-capabilities');assert capabilities.get(args.engine) and capabilities.get('batch')
    originals={str(path.resolve()):hashlib.sha256(path.read_bytes()).hexdigest() for path in args.video+args.reference}
    def upload(path,role):
        asset=request('/edit-assets?role='+role,path.read_bytes(),{'Content-Type':'video/mp4','X-Video-Name':quote(path.name)})
        assert asset['sha256']==originals[str(path.resolve())]
        print('ENVIADO '+role+' '+path.name,flush=True);return asset['id']
    refs=[upload(path,'reference') for path in args.reference]
    videos=[upload(path,'video') for path in args.video]
    request('/edit-batch',json.dumps({'videos':videos,'references':refs,'engine':args.engine,'instructions':args.instructions}).encode(),{'Content-Type':'application/json'})
    started=time.monotonic();previous=None
    while True:
        state=request('/edit-status')
        progress=(state.get('stage'),state.get('current'),state.get('completed'))
        if progress!=previous:print('PROGRESSO '+str(progress),flush=True);previous=progress
        if state.get('finished'):break
        if time.monotonic()-started>2400:raise TimeoutError('Lote não concluiu em 40 minutos')
        time.sleep(2)
    assert state.get('completed')==len(args.video),state
    assert len(state['reference_profile']['referencias'])==len(args.reference)
    results=[]
    for index,item in enumerate(state['items']):
        assert item['status']=='completed',item
        target=args.output/('resultado_referencia_'+str(index+1)+'.mp4')
        req=urllib.request.Request(args.url+'/edit-result?item='+str(index),headers={'Origin':args.url})
        with urllib.request.urlopen(req,timeout=90) as response:target.write_bytes(response.read())
        metadata=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(target)]))
        stream=next(s for s in metadata['streams'] if s['codec_type']=='video')
        assert (stream['width'],stream['height'])==(1080,1920)
        assert stream['pix_fmt']=='yuv420p'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)
        report=json.loads(Path(item['output']).with_suffix('.json').read_text(encoding='utf-8'))
        if args.engine=='reference':
            assert report['referencia']['referencias'][0]['sha256']==originals[str(args.reference[0].resolve())]
            assert abs(float(metadata['format']['duration'])-report['duracao'])<.1
        else:
            assert report['template']=='comparacao-profissional-n1' and not report['preview']
            assert abs(float(metadata['format']['duration'])-report['duration'])<.1
            assert report['source_sha256']==originals[str(args.video[index].resolve())]
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-ss','2','-i',str(target),'-frames:v','1',str(args.output/('quadro_referencia_'+str(index+1)+'.png'))],check=True)
        results.append({'name':item['name'],'path':str(target.resolve()),'duration':metadata['format']['duration'],
                        'bytes':target.stat().st_size,'captions':report.get('legendas'),'report':report})
    for name,digest in originals.items():assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
    result={'ok':True,'seconds':round(time.monotonic()-started,1),'videos':results,'source_hashes':originals,'job_id':state['job_id'],'instruction_plan':state.get('instruction_plan')}
    (args.output/'render-reference-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('LOTE REAL APROVADO '+str(len(results))+' vídeos; originais preservados.',flush=True)


if __name__=='__main__':main()
