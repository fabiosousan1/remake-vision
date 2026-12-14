"""Composição clara/escura com apresentador recortado e prévia real de 12 s.

Modelo específico da referência reconhecida; não é reconstrução universal.
Usa FFmpeg/ASS e ONNX já instalados, preservando o arquivo e a voz originais.
"""
from pathlib import Path
import hashlib,json,math,os,shutil,subprocess,tempfile,uuid
import cv2
import numpy as np
import modelo_cards_n1 as cards
from midia_n1 import probe,transcribe,validate_output
from recorte_n1 import prepare as cutout,progress,sha

ROOT=Path(__file__).resolve().parent


def words_for(source,transcript=None):
    digest=sha(source)
    cache=Path(os.environ.get('N1_SPEECH_CACHE',str(ROOT/'cache/speech')))/(digest+'.json')
    if transcript:
        saved=json.loads(Path(transcript).read_text('utf-8'))
        words=[(w['startMs']/1000,w['endMs']/1000,w['text']) for w in saved]
    else:
        try:
            saved=json.loads(cache.read_text('utf-8'))
            if saved['source_sha256']==digest and saved['model']=='small':return saved['words']
        except (OSError,ValueError,KeyError,TypeError):pass
        progress('transcrevendo',0)
        words=transcribe(source,'small')
    # A transcrição é sempre a própria fala; nada é importado da referência.
    if any(len(w)!=3 or not all(math.isfinite(v) for v in w[:2]) or w[0]<0 or w[1]<=w[0] for w in words):raise ValueError('Transcrição inválida.')
    cache.parent.mkdir(parents=True,exist_ok=True)
    temporary=cache.with_name(cache.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        temporary.write_text(json.dumps({'source_sha256':digest,'model':'small','words':words},ensure_ascii=False),'utf-8')
        os.replace(temporary,cache)
    finally:temporary.unlink(missing_ok=True)
    progress('transcrevendo',100)
    return words


def build_plan(duration,words,instructions='',preview=False):
    plan=cards.build_plan(duration,words,instructions)
    from instrucoes_n1 import validate
    from estilos_visuais_n1 import configuration
    plan['visual']=configuration(validate(instructions),plan['features']['motion'])
    plan['features']['motion']=plan['visual']['motion_enabled']
    output_duration=min(duration,12) if preview else duration
    plan.update(compositionId='N1PresenterLayers',templateId='cards-recorte-v2',sourceDuration=duration,
                duration=output_duration,outputKind='preview' if preview else 'full',previewSeconds=12 if preview else None)
    plan['scenes']=[{**s,'end':min(s['end'],output_duration)} for s in plan['scenes'] if s['start']<output_duration]
    plan['words']=[{**w,'end':min(w['end'],output_duration)} for w in plan['words'] if w['start']<output_duration]
    for scene in plan['scenes']:
        scene['layers']=[{'type':kind,'order':i,'start':scene['start'],'end':scene['end']} for i,kind in enumerate(
            ('gradient-background','back-graphics','presenter-alpha','front-cards','active-word-captions','original-audio'))]
        bubble=scene['layout'].startswith('bubble')
        presenter=scene['layers'][2]
        presenter['placement']={'x':80 if scene['layout'].endswith('left') else 680,'y':230,'width':320,'height':320,'mask':'subject-alpha intersect circle'} if bubble else {'x':90,'y':390,'width':900,'maxHeight':1480,'mask':'subject-alpha'}
        presenter['animation']={'kind':'ease-out-cubic','duration':plan['visual']['entry_duration'],'offsetY':plan['visual']['avatar_offset'] if bubble else plan['visual']['presenter_offset'],'enabled':plan['features']['motion']}
        presenter['enabled']=scene['layout']!='full'
        scene['layers'][4]['placement']={'x':540,'y':1660,'fontSize':82 if plan['visual']['caption']=='pop' else 44 if plan['visual']['caption']=='discreta' else 56,'activeWord':plan['visual']['caption']!='discreta','style':plan['visual']['caption']}
    plan['limitations']=['Modelo específico claro/escuro; adapta cenas e textos ao assunto do bruto, sem cópia pixel a pixel.',
                         'O recorte pode precisar de revisão em cabelo, mãos e objetos. A primeira execução em CPU demora mais; as camadas são reutilizadas.']
    return plan


def graphic_scripts(plan):
    # Reutiliza os cartões existentes, reposicionando a moldura abaixo da cabeça.
    foreground=cards.make_ass({**plan,'words':[],'presenter_cutout':True})
    events=[];p=plan['palette']
    for scene in plan['scenes']:
        if scene['layout'].startswith('card'):
            ink=p['accent'];label=cards.safe(scene['label'][:18])
            events.append(f"Dialogue: 0,{cards.stamp(scene['start'])},{cards.stamp(scene['end'])},Default,,0,0,0,,"+
                          f'{{\\an5\\pos(540,920)\\fs88\\c&H{cards.color(ink)}&\\1a&HE8&\\bord0}}'+label)
    header=foreground.split('[Events]')[0]+'[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    background=header+'\n'.join(events)+'\n'
    from legendas_visuais_n1 import caption_events,BOX_STYLE
    if plan['visual']['caption']=='caixa':foreground=foreground.replace('[Events]',BOX_STYLE+'[Events]')
    foreground+=caption_events(plan)
    return background,foreground


def backgrounds(folder,scale,palette):
    h,w=round(1920*scale),round(1080*scale)
    yy,xx=np.mgrid[:h,:w];glow=np.exp(-((xx/w-.55)**2*4+(yy/h-.3)**2*3))[:,:,None]
    for name,base,delta in [('light',np.array([248,250,248]),np.array([3,-2,3])),('dark',np.array([8,19,10]),np.array([16,28,12]))]:
        rgb=np.clip(base+glow*delta,0,255).astype(np.uint8)
        if not cv2.imwrite(str(folder/(name+'.png')),cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR)):raise ValueError('Falha no fundo.')
    ph,pw,r=round(870*scale),round(900*scale),48*scale
    y,x=np.mgrid[:ph,:pw].astype(np.float32)
    qx=np.abs(x-(pw-1)/2)-(pw/2-r);qy=np.abs(y-(ph-1)/2)-(ph/2-r)
    distance=np.sqrt(np.maximum(qx,0)**2+np.maximum(qy,0)**2)+np.minimum(np.maximum(qx,qy),0)-r
    panel=np.zeros((ph,pw,4),np.uint8);panel[:,:,:3]=[222,234,224];panel[:,:,3]=np.clip((.5-distance)*255,0,255).astype(np.uint8)
    panel[np.abs(distance)<1.5*scale,:3]=[109,182,85]
    cv2.imwrite(str(folder/'panel.png'),panel)


def edit(video,references,output,instructions='',profile=None,transcript=None,render_scale=None,preview=False):
    source,target=validate_output(video,output)
    if not cards.matched_model(references):raise ValueError('Camadas com recorte disponíveis para a referência clara/escura. Use a edição padrão para outras referências.')
    if target in [Path(p).resolve() for p in references]:raise ValueError('Não substitua a referência.')
    if render_scale is None:render_scale=.5 if preview else 1
    if render_scale not in (.5,1):raise ValueError('Escala inválida.')
    meta=probe(source);duration=float(meta['format']['duration'])
    words=words_for(source,transcript);plan=build_plan(duration,words,instructions,preview)
    matte=cutout(source,limit_seconds=12 if preview else None)
    mw,mh=matte['settings']['width'],matte['settings']['height'];scale=render_scale
    W,H=round(1080*scale),round(1920*scale);pw=round(900*scale);ph=round(mh*pw/mw/2)*2
    crop_height=min(ph,round(1480*scale));B=round(320*scale)
    face_y=cards.face_crop(source,mw,mh);square=min(mw,mh)//2*2;face_y=round(max(0,min(mh-square,face_y))/2)*2
    length=plan['duration']
    def flags(predicate):return '+'.join(f"gte(t,{s['start']:.3f})*lt(t,{s['end']:.3f})" for s in plan['scenes'] if predicate(s['layout'])) or '0'
    slide='+'.join(f"gte(t,{s['start']:.3f})*lt(t,{s['end']:.3f})*pow(1-min(1,max(0,t-{s['start']:.3f})/{plan['visual']['entry_duration']}),3)" for s in plan['scenes']) if plan['features']['motion'] else '0'
    with tempfile.TemporaryDirectory(prefix='vision_layers_') as tmp:
        folder=Path(tmp);backgrounds(folder,scale,plan['palette']);cards.masks(folder,scale)
        back,front=graphic_scripts(plan);(folder/'back.ass').write_text(back,'utf-8');(folder/'front.ass').write_text(front,'utf-8')
        graph=(f'[1:v]fps=30,tpad=stop_mode=clone:stop_duration=1,split=2[prgb][frgb];[2:v]fps=30,tpad=stop_mode=clone:stop_duration=1,split=2[pa][fa];'
               f'[prgb]scale={pw}:{ph},crop={pw}:{crop_height}:0:0,format=rgba[p];[pa]scale={pw}:{ph},crop={pw}:{crop_height}:0:0,format=gray[a];[p][a]alphamerge[presenter];'
               f'[frgb]crop={square}:{square}:0:{face_y},scale={B}:{B},format=rgba[f];[fa]crop={square}:{square}:0:{face_y},scale={B}:{B},format=gray[mask];'
               f'[mask][5:v]blend=all_mode=multiply[roundmask];[f][roundmask]alphamerge,split=2[left][right];'
               f'[3:v][4:v]overlay=0:0:enable=\'{flags(lambda x:"dark" in x)}\',ass=back.ass[bg];'
               f'[0:v]fps=30,scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2[full];'
               f'[bg][full]overlay=0:0:enable=\'{flags(lambda x:x=="full")}\'[v0];'
               f'[v0][6:v]overlay={round(90*scale)}:{round(1000*scale)}:enable=\'{flags(lambda x:x.startswith("card"))}\'[v1];'
               f'[v1][presenter]overlay={round(90*scale)}:y=\'{round(390*scale)}+{round(plan['visual']['presenter_offset']*scale)}*({slide})\':enable=\'{flags(lambda x:x.startswith("card"))}\'[v2];'
               f'[v2][left]overlay={round(80*scale)}:y=\'{round(230*scale)}+{round(plan['visual']['avatar_offset']*scale)}*({slide})\':enable=\'{flags(lambda x:x.endswith("left"))}\'[v3];'
               f'[v3][right]overlay={round(680*scale)}:y=\'{round(230*scale)}+{round(plan['visual']['avatar_offset']*scale)}*({slide})\':enable=\'{flags(lambda x:x.endswith("right"))}\',ass=front.ass[v]')
        render=folder/'render.mp4'
        cmd=['ffmpeg','-nostdin','-n','-hide_banner','-loglevel','warning','-i',str(source),'-i',matte['foreground'],'-i',matte['alpha']]
        for name in ('light','dark','circle','panel'):cmd+=['-loop','1','-framerate','30','-i',str(folder/(name+'.png'))]
        cmd+=['-filter_complex_threads','2','-filter_complex',graph,'-map','[v]','-map','0:a:0?','-t',str(length),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-progress','pipe:1','-nostats','-movflags','+faststart',str(render)]
        progress('compondo',0,output_kind=plan['outputKind'],duration=length)
        subprocess.run(cmd,cwd=folder,check=True,timeout=7200)
        actual=probe(render);stream=next(s for s in actual['streams'] if s['codec_type']=='video')
        if (stream['width'],stream['height'])!=(W,H) or abs(float(actual['format']['duration'])-length)>.3:raise ValueError('Duração/resolução inválida.')
        if any(s['codec_type']=='audio' for s in meta['streams']) and not any(s['codec_type']=='audio' for s in actual['streams']):raise ValueError('Voz ausente.')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(render),'-f','null','-'],check=True,timeout=7200)
        with target.open('xb') as out,render.open('rb') as inp:shutil.copyfileobj(inp,out)
    plan['matting']={'model':'RVM MobileNetV3','cache_hit':matte['cache_hit'],'width':mw,'height':mh}
    target.with_suffix('.modelo.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf-8')
    report={'output':str(target),'motor':'FFmpeg + ASS + recorte RVM','template':plan['templateId'],'duration':length,'source_duration':duration,'output_kind':plan['outputKind'],'scenes':len(plan['scenes']),'limitations':plan['limitations']}
    target.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    progress('concluido',100);return report
