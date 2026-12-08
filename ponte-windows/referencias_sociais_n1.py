"""Captação e análise técnica de referências públicas com extratores já instalados."""
from pathlib import Path
from datetime import datetime,timezone
from functools import lru_cache
import argparse,hashlib,json,re,subprocess,sys,os,urllib.request
from links_sociais_n1 import identify,batch

MEDIA={'.mp4','.mkv','.webm','.mov','.jpg','.jpeg','.png','.webp'}
IMAGES={'.jpg','.jpeg','.png','.webp'}


class AccessUnavailable(ValueError):pass


def resolve_short(item):
    if not item['short']:return item
    class SafeRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            target=identify(newurl)
            if target['platform']!=item['platform']:raise AccessUnavailable('O link curto saiu da plataforma esperada.')
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    request=urllib.request.Request(item['url'],headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.build_opener(SafeRedirect).open(request,timeout=20) as response:
        resolved=identify(response.url,item['format'],item['goal'])
    if resolved['short']:raise AccessUnavailable('Copie o link completo da publicação; o link curto exige navegação na plataforma.')
    return resolved


def metric(metadata,*keys):
    return next((metadata[key] for key in keys if isinstance(metadata.get(key),(int,float)) and not isinstance(metadata[key],bool) and metadata[key]>=0),None)


def public_metadata(metadata):
    def text(*keys):return next((str(metadata[key])[:5000] for key in keys if isinstance(metadata.get(key),(str,int)) and str(metadata[key]).strip()),None)
    return {'title':text('title','description','caption'),'description':text('description','caption','content'),
            'creator':text('uploader','author','user','username'),'views':metric(metadata,'view_count','views'),
            'likes':metric(metadata,'like_count','likes'),'comments':metric(metadata,'comment_count','comments'),
            'shares':metric(metadata,'share_count','shares'),'duration':metric(metadata,'duration')}


def provider_for(item):
    url=item['url'];platform=item['platform']
    return 'gallery-dl' if platform=='Pinterest' or (platform=='Instagram' and any(path in url for path in ('/p/','/stories/'))) or (platform=='TikTok' and '/photo/' in url) else 'yt-dlp'


def fetch_media(item,folder):
    item=resolve_short(item);folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    gallery=provider_for(item)=='gallery-dl'
    if gallery:
        common=[sys.executable,'-m','gallery_dl','--config-ignore','--http-timeout','20','-R','1','--range','1-30','--post-range','1-1']
        metadata_run=subprocess.run([*common,'-j',item['url']],capture_output=True,encoding='utf-8',errors='replace',timeout=100)
        if metadata_run.returncode:raise AccessUnavailable((metadata_run.stderr or 'A plataforma não disponibilizou a publicação.')[-500:])
        records=json.loads(metadata_run.stdout)
        metadata=next((row[-1] for row in records if isinstance(row,list) and isinstance(row[-1],dict)),{})
        result=subprocess.run([*common,'--filesize-max','250M','-D',str(folder),'-f','{num:03}.{extension}',item['url']],capture_output=True,encoding='utf-8',errors='replace',timeout=300)
        if result.returncode:raise AccessUnavailable((result.stderr or 'A plataforma não liberou a mídia.')[-500:])
    else:
        from yt_dlp import YoutubeDL
        from yt_dlp.utils import match_filter_func
        class Quiet:
            def debug(self,*args):pass
            def warning(self,*args):pass
            def error(self,*args):pass
        options={'quiet':True,'no_warnings':True,'logger':Quiet(),'noplaylist':True,'socket_timeout':20,'retries':1,
                 'max_filesize':250*1024*1024,'restrictfilenames':True,'outtmpl':str(folder/'%(id)s.%(ext)s'),
                 'format':'bv*[height<=1080]+ba/b[height<=1080]/best','merge_output_format':'mp4','js_runtimes':{'node':{}},'match_filter':match_filter_func('duration <= 300')}
        with YoutubeDL(options) as downloader:metadata=downloader.extract_info(item['url'],download=True)
        if not metadata:raise AccessUnavailable('Vídeo não disponível ou maior que o limite de 5 minutos.')
    paths=[path for path in sorted(folder.iterdir()) if path.is_file() and path.suffix.lower() in MEDIA and path.resolve().is_relative_to(folder.resolve())]
    if not paths:raise AccessUnavailable('Nenhuma mídia acessível. Conteúdo privado, expirado ou com login deve ser importado manualmente.')
    if len(paths)>30 or any(path.stat().st_size>250*1024*1024 for path in paths):raise ValueError('A referência excede os limites de 30 mídias ou 250 MB por arquivo.')
    return item,public_metadata(metadata),paths


@lru_cache(maxsize=1)
def speech_model():
    from faster_whisper import WhisperModel
    return WhisperModel(os.environ.get('N1_ANALYSIS_MODEL','tiny'),device='cpu',compute_type='int8',local_files_only=os.environ.get('HF_HUB_OFFLINE')=='1')


def inspect_media(paths):
    import cv2,numpy as np
    from estilo_referencia_n1 import analyze_reference
    from midia_n1 import probe
    results=[]
    for position,path in enumerate(paths,1):
        evidence={'position':position,'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        if path.suffix.lower() in IMAGES:
            frame=cv2.imread(str(path))
            if frame is None:raise ValueError('Imagem ilegível: '+path.name)
            height,width=frame.shape[:2];pixels=cv2.resize(frame,(100,100))
            evidence.update(type='image',width=width,height=height,rgb_mean=pixels.mean(axis=(0,1))[::-1].round().astype(int).tolist(),text_status='Texto dos slides requer leitura visual; não foi transcrito automaticamente.')
        else:
            data=probe(path);duration=float(data['format']['duration'])
            if duration>300:raise ValueError('Use um vídeo ou trecho de até 5 minutos para esta análise.')
            evidence.update(type='video',duration=duration,visual=analyze_reference(path))
            if any(stream['codec_type']=='audio' for stream in data['streams']):
                try:
                    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-vn','-ac','1','-ar','16000','-f','f32le','-'],timeout=90)
                    segments,info=speech_model().transcribe(np.frombuffer(raw,dtype=np.float32).copy(),beam_size=1,word_timestamps=True,vad_filter=True)
                    words=[{'start':float(word.start),'end':float(word.end),'text':word.word.strip()} for segment in segments for word in segment.words or []]
                    evidence['speech']={'status':'transcribed','language':info.language,'text':' '.join(word['text'] for word in words),
                                        'opening_spoken':' '.join(word['text'] for word in words if word['start']<3),
                                        'closing_spoken':' '.join(word['text'] for word in words if word['end']>duration-8)}
                    evidence['speech']['cta_in_speech']=bool(re.search(r'\b(coment|salv|compartilh|sig[au]|compr|cliqu|baix|acesse|respond|envie|link|comment|follow|save|buy|download|dm)',evidence['speech']['closing_spoken'],re.I))
                except Exception as error:evidence['speech']={'status':'unavailable','reason':str(error)[-250:]}
            else:evidence['speech']={'status':'no_audio'}
        results.append(evidence)
    return results


def recommendations(format,goal):
    opening={'Stories':'Conecte as telas com uma ideia por tela e uma pergunta ou resposta no fechamento.','Imagem':'Use uma promessa legível na peça e evidência concreta na legenda.',
             'Carrosséis':'Use capa com promessa específica, progressão slide a slide e fechamento que convide a salvar ou compartilhar.'}.get(format,'Teste um gancho claro nos primeiros 3 segundos e cortes ligados à fala.')
    objective={'Alcance / viral':'Teste curiosidade e compartilhamento; valide com dados comparáveis, sem prometer viralidade.',
               'Engajamento':'Convide a uma resposta concreta, comentário útil, salvamento ou compartilhamento.',
               'Autoridade':'Mostre explicação, processo ou evidência verificável antes de apresentar uma conclusão.',
               'Vendas':'Conecte problema, benefício e prova real a um próximo passo claro; não invente resultados.'}[goal]
    return [opening,objective,'Adapte estrutura e linguagem ao seu posicionamento; não copie pessoas, marcas ou falas da referência.']


def analyze(item,root):
    token=hashlib.sha256(item['url'].encode()).hexdigest();folder=Path(root)/token
    folder.mkdir(parents=True,exist_ok=True)
    resolved,metadata,paths=fetch_media(item,folder/'media')
    observations=inspect_media(paths)
    format=resolved['format']
    if format=='Auto':format='Carrosséis' if len(paths)>1 else 'Reels' if observations[0]['type']=='video' else 'Imagem'
    views=metadata['views'];counts=[metadata[key] for key in ('likes','comments')]
    rate=round(sum(counts)/views*100,3) if views and all(value is not None for value in counts) else None
    result={'reference':{**resolved,'format':format},'accessed_at':datetime.now(timezone.utc).isoformat(),'metadata':metadata,
            'observations':observations,'partial_engagement_rate':rate,'viral_status':'Não verificado: faltam métricas comparáveis e contexto de distribuição.',
            'suggestions':recommendations(format,item['goal']),'limits':['Análise técnica e transcrição local; sugestões editoriais são hipóteses.','A transcrição automática pode conter erros e deve ser revisada.','Retenção, conversões, texto sobreposto e leitura semântica dos slides não são inferidos de metadados.']}
    (folder/'analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result


def search_youtube(query,limit=5):
    if not isinstance(query,str) or not 3<=len(query.strip())<=200:raise ValueError('Informe um tema de 3 a 200 caracteres.')
    from yt_dlp import YoutubeDL
    with YoutubeDL({'quiet':True,'no_warnings':True,'extract_flat':True,'skip_download':True,'socket_timeout':20,'retries':1}) as downloader:
        data=downloader.extract_info('ytsearch'+str(min(8,max(1,int(limit))))+':'+query.strip(),download=False)
    rows=[]
    for entry in data.get('entries',[]):
        if not entry:continue
        try:item=identify('https://www.youtube.com/watch?v='+entry['id'])
        except (KeyError,ValueError):continue
        rows.append({**item,'title':entry.get('title'),'views':entry.get('view_count'),'duration':entry.get('duration')})
    return rows


def main():
    parser=argparse.ArgumentParser(description='Identificar e analisar links de referência individuais.')
    parser.add_argument('urls',nargs='*');parser.add_argument('--search');parser.add_argument('--local',type=Path,action='append',default=[]);parser.add_argument('--goal',choices=('Alcance / viral','Engajamento','Autoridade','Vendas'),default='Alcance / viral')
    parser.add_argument('--format',choices=('Auto','Reels','Stories','Carrosséis','Vídeo'),default='Auto');parser.add_argument('--analyze',action='store_true');parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.search:print(json.dumps(search_youtube(args.search),ensure_ascii=False));return
    root=args.output or Path.home()/'Downloads/ESTILO_N1_Referencias/AnalisesSociais'
    if args.local:
        paths=[path.resolve() for path in args.local]
        if len(paths)>30 or any(not path.is_file() or path.stat().st_size>250*1024*1024 or path.suffix.lower() not in MEDIA for path in paths):parser.error('Use até 30 arquivos locais de mídia, com até 250 MB cada.')
        observations=inspect_media(paths);format=args.format if args.format!='Auto' else 'Carrosséis' if len(paths)>1 else 'Vídeo' if observations[0]['type']=='video' else 'Imagem'
        report={'source':'arquivos locais escolhidos pelo usuário','format':format,'goal':args.goal,'observations':observations,'suggestions':recommendations(format,args.goal),'viral_status':'Não verificado: os arquivos locais não fornecem métricas de publicação.'}
        root.mkdir(parents=True,exist_ok=True);out=root/('analise-local-'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')+'.json');out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'report':str(out),'media':len(paths)},ensure_ascii=False));return
    if not args.urls:parser.error('Informe links individuais ou --search "tema da busca".')
    items=batch({'items':[{'url':url,'goal':args.goal,'format':args.format} for url in args.urls]})
    for item in items:
        try:print(json.dumps(analyze(item,root) if args.analyze else item,ensure_ascii=False),flush=True)
        except Exception as error:print(json.dumps({'reference':item,'status':'unavailable','error':str(error)},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
