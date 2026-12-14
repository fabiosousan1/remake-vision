"""Camadas de apresentador/alpha com RVM ONNX; inferência sequencial e cache.

Modelo de PeterL1n/RobustVideoMatting (GPL-3.0), carregado como recurso externo.
Não altera o vídeo de entrada e não inclui ou substitui pacotes instalados.
"""
from pathlib import Path
import hashlib,json,math,os,subprocess,tempfile,time,urllib.request,uuid
from midia_n1 import probe

ROOT=Path(__file__).resolve().parent
MODEL_NAME='rvm_mobilenetv3_fp32.onnx'
MODEL_URL='https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/'+MODEL_NAME
MODEL_SHA='88d4531297118f595bf2fd60f6f566aec2e559393802d1f436c380f0cbbd2828'
MODEL_SIZE=14975696
VERSION=1


def progress(phase,percent,**details):
    print('N1_PROGRESS '+json.dumps({'phase':phase,'percent':round(max(0,min(100,float(percent))),1),**details}),flush=True)


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def model_path(download=True):
    path=Path(os.environ.get('N1_MATTE_MODEL',str(ROOT/'models'/MODEL_NAME))).resolve()
    if path.is_file():
        if sha(path)!=MODEL_SHA:raise ValueError('O modelo de recorte não corresponde à versão verificada.')
        return path
    if not download:raise FileNotFoundError('Modelo de recorte ainda não baixado.')
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+'.partial-'+uuid.uuid4().hex)
    try:
        request=urllib.request.Request(MODEL_URL,headers={'User-Agent':'VISION-matting'})
        total=0
        with urllib.request.urlopen(request,timeout=120) as response,temporary.open('xb') as output:
            while chunk:=response.read(1024*1024):
                output.write(chunk);total+=len(chunk);progress('baixando_modelo',100*total/MODEL_SIZE)
        if total!=MODEL_SIZE or sha(temporary)!=MODEL_SHA:raise ValueError('Falha na verificação do modelo baixado.')
        os.replace(temporary,path)
    finally:temporary.unlink(missing_ok=True)
    return path


def available():
    import importlib.util
    enabled=all(importlib.util.find_spec(name) for name in ('onnxruntime','numpy','cv2'))
    path=Path(os.environ.get('N1_MATTE_MODEL',str(ROOT/'models'/MODEL_NAME)))
    return {'available':enabled,'model_ready':path.is_file(),'runtime':'ONNX Runtime CPU','model':'RVM MobileNetV3',
            'supported_models':['cards-claro-escuro-v1'],'first_run_download_bytes':MODEL_SIZE}


def cache_info(source,max_height=960,limit_seconds=None):
    if max_height not in (640,960,1280):raise ValueError('Qualidade do recorte inválida.')
    metadata=probe(source);stream=next(s for s in metadata['streams'] if s['codec_type']=='video')
    width,height=stream['width'],stream['height']
    rotation=next((abs(int(s.get('rotation',0)))%180 for s in stream.get('side_data_list',[]) if 'rotation' in s),0)
    if rotation==90:width,height=height,width
    factor=min(1,max_height/max(width,height));width=max(2,round(width*factor/2)*2);height=max(2,round(height*factor/2)*2)
    settings={'source_sha256':sha(source),'model_sha256':MODEL_SHA,'version':VERSION,'width':width,'height':height,
              'fps':30,'downsample_ratio':min(1,384/max(width,height))}
    duration=float(metadata['format']['duration'])
    if limit_seconds is not None:
        if isinstance(limit_seconds,bool) or not isinstance(limit_seconds,(int,float)) or not math.isfinite(limit_seconds) or not .3<=limit_seconds<=12:raise ValueError('Prévia de recorte inválida.')
        if duration>limit_seconds:settings['limit_seconds']=limit_seconds;duration=limit_seconds
    key=hashlib.sha256(json.dumps(settings,sort_keys=True).encode()).hexdigest()
    root=Path(os.environ.get('N1_MATTE_CACHE',str(ROOT/'cache/matting'))).resolve()
    return root/key,settings,duration


def valid_cached(folder,settings):
    try:
        data=json.loads((folder/'manifest.json').read_text('utf-8'))
        if data['settings']!=settings:return None
        for name in ('foreground.mp4','alpha.mkv'):
            path=folder/name
            if not path.is_file() or path.stat().st_size!=data['files'][name]['size'] or sha(path)!=data['files'][name]['sha256']:return None
        return {**data,'foreground':str(folder/'foreground.mp4'),'alpha':str(folder/'alpha.mkv'),'cache_hit':True}
    except (OSError,ValueError,KeyError,TypeError):return None


def prepare(source,max_height=960,limit_seconds=None):
    source=Path(source).resolve();folder,settings,duration=cache_info(source,max_height)
    cached=valid_cached(folder,settings)
    if not cached and limit_seconds is not None:
        folder,settings,duration=cache_info(source,max_height,limit_seconds)
        cached=valid_cached(folder,settings)
    if cached:
        progress('recorte',100,cache_hit=True);return cached
    import numpy as np
    model=model_path()
    import onnxruntime as ort
    options=ort.SessionOptions();options.intra_op_num_threads=min(2,os.cpu_count() or 1);options.inter_op_num_threads=1
    session=ort.InferenceSession(str(model),sess_options=options,providers=['CPUExecutionProvider'])
    folder.mkdir(parents=True,exist_ok=True)
    width,height,fps=settings['width'],settings['height'],settings['fps'];expected=max(1,round(duration*fps))
    identifier=uuid.uuid4().hex;fg=folder/('foreground.'+identifier+'.mp4');alpha=folder/('alpha.'+identifier+'.mkv')
    logs=[];processes=[];frames=0;start=time.monotonic();completed=False
    try:
        for name in ('decoder','foreground','alpha'):
            logs.append((folder/(name+'.'+identifier+'.log')).open('w',encoding='utf-8'))
        reader=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',str(source),'-t',str(duration),'-an','-vf',f'fps={fps},scale={width}:{height}:flags=lanczos',
                                 '-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE,stderr=logs[0])
        processes.append(reader)
        writer_fg=subprocess.Popen(['ffmpeg','-nostdin','-n','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r',str(fps),'-i','pipe:0',
                                    '-an','-c:v','libx264','-threads','1','-preset','veryfast','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(fg)],stdin=subprocess.PIPE,stderr=logs[1])
        processes.append(writer_fg)
        writer_a=subprocess.Popen(['ffmpeg','-nostdin','-n','-v','error','-f','rawvideo','-pix_fmt','gray','-s',f'{width}x{height}','-r',str(fps),'-i','pipe:0',
                                   '-an','-c:v','ffv1','-threads','1','-level','3','-pix_fmt','gray',str(alpha)],stdin=subprocess.PIPE,stderr=logs[2])
        processes.append(writer_a)
        recurrent=[np.zeros((1,1,1,1),np.float32) for _ in range(4)];ratio=np.array([settings['downsample_ratio']],np.float32)
        last=-1;coverage=[];progress('recorte',0,frames=0,total=expected)
        while True:
            raw=reader.stdout.read(width*height*3)
            if not raw:break
            if len(raw)!=width*height*3:raise ValueError('Quadro incompleto durante o recorte.')
            if time.monotonic()-start>7200:raise TimeoutError('O recorte excedeu o tempo permitido.')
            image=np.frombuffer(raw,np.uint8).reshape(height,width,3).astype(np.float32)/255
            tensor=np.ascontiguousarray(image.transpose(2,0,1)[None])
            output=session.run(None,{'src':tensor,**{f'r{i+1}i':state for i,state in enumerate(recurrent)},'downsample_ratio':ratio})
            foreground,matte,*recurrent=output
            if not np.isfinite(matte).all() or not np.isfinite(foreground).all():raise ValueError('O modelo retornou uma máscara inválida.')
            rgb=(np.clip(foreground[0].transpose(1,2,0),0,1)*255).astype(np.uint8)
            mask=(np.clip(matte[0,0],0,1)*255).astype(np.uint8)
            writer_fg.stdin.write(rgb.tobytes());writer_a.stdin.write(mask.tobytes());frames+=1
            if frames%30==0:coverage.append(float(np.mean(mask>127)))
            current=min(99,int(100*frames/expected))
            if current>=last+2:
                progress('recorte',current,frames=frames,total=expected,fps=round(frames/(time.monotonic()-start),2));last=current
        reader.stdout.close();writer_fg.stdin.close();writer_a.stdin.close()
        for process in processes:
            if process.wait(timeout=180)!=0:raise RuntimeError('Falha ao ler ou salvar camadas do recorte.')
        if frames<1 or abs(frames-expected)>2:raise ValueError('A quantidade de quadros do recorte não corresponde ao vídeo.')
        for path in (fg,alpha):
            stream=next(s for s in probe(path)['streams'] if s['codec_type']=='video')
            if (stream['width'],stream['height'])!=(width,height):raise ValueError('Camada com resolução incorreta.')
        os.replace(fg,folder/'foreground.mp4');os.replace(alpha,folder/'alpha.mkv')
        data={'settings':settings,'frames':frames,'duration':frames/fps,'inference_seconds':round(time.monotonic()-start,2),
              'mean_subject_coverage':float(np.mean(coverage)) if coverage else None,
              'files':{name:{'size':(folder/name).stat().st_size,'sha256':sha(folder/name)} for name in ('foreground.mp4','alpha.mkv')}}
        temporary=folder/('manifest.'+identifier+'.json');temporary.write_text(json.dumps(data,indent=2),'utf-8');os.replace(temporary,folder/'manifest.json')
        completed=True;progress('recorte',100,frames=frames,total=expected)
        return {**data,'foreground':str(folder/'foreground.mp4'),'alpha':str(folder/'alpha.mkv'),'cache_hit':False}
    finally:
        for process in processes:
            if process.poll() is None:process.kill()
            process.wait()
        for log in logs:log.close()
        if not completed:
            fg.unlink(missing_ok=True);alpha.unlink(missing_ok=True)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('video');parser.add_argument('--max-height',type=int,default=960)
    args=parser.parse_args();print(json.dumps(prepare(args.video,args.max_height),ensure_ascii=False))
