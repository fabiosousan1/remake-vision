"""Plano de motion autoral: uma timeline para imagem, legenda e som."""
from pathlib import Path
import hashlib,json,math,re,subprocess,tempfile
from midia_n1 import probe,validate_output

ROOT=Path(__file__).resolve().parent
PRESETS={
 'autoridade':{'label':'Autoridade Cinematográfica Editorial','zoom':1.055,'every':2,'grade':'contrast(1.06) saturate(.94) brightness(1.02) sepia(.07)','music':'suave'},
 'impacto':{'label':'Impacto Pro','zoom':1.16,'every':2,'grade':'contrast(1.09) saturate(1.07) brightness(1.03)','music':'energetica'},
 'tutorial':{'label':'Tutorial','zoom':1.045,'every':3,'grade':'contrast(1.02) saturate(1.0)','music':'suave'}}
COLORS={'lima':'#D7FF62','laranja':'#FF962E'}
STOP=set('a o as os de do da dos das e é em no na nos nas um uma para por que se eu você ele ela isso com não muito tem ter mais ao me meu sua seu'.split())

def settings(value):
    if not isinstance(value,dict):raise ValueError('Escolha um preset de edição.')
    preset=value.get('preset','impacto')
    if preset not in PRESETS:raise ValueError('Preset inválido.')
    brand=value.get('brand') or {}
    if not isinstance(brand,dict):raise ValueError('Marca inválida.')
    cleaned={}
    for key,limit,default in [('name',36,'VISION'),('signature',60,''),('cta',80,'')]:
        text=brand.get(key,default)
        if not isinstance(text,str) or len(text)>limit or any(ord(c)<32 for c in text):raise ValueError('Texto da marca inválido.')
        cleaned[key]=text.strip()
    color=brand.get('color','lima')
    if color not in COLORS:raise ValueError('Escolha lima ou laranja para a marca.')
    cleaned.update(color=color,accent=COLORS[color],displayFont='VisionAnton',captionFont='VisionMontserrat')
    logo=brand.get('logo','')
    if logo:
        import base64,io
        from PIL import Image
        if not isinstance(logo,str) or len(logo)>280000 or not logo.startswith('data:image/png;base64,'):raise ValueError('Use um logo PNG de até 200 KB.')
        try:
            raw=base64.b64decode(logo.split(',')[1],validate=True)
            if len(raw)>200*1024:raise ValueError()
            with Image.open(io.BytesIO(raw)) as image:
                if image.format!='PNG' or image.width>2048 or image.height>2048:raise ValueError()
                image.verify()
        except Exception as exc:raise ValueError('Logo PNG inválido.') from exc
    cleaned['logo']=logo
    burn=value.get('burnCaptions',True)
    if type(burn) is not bool:raise ValueError('Opção de legenda inválida.')
    audio=value.get('audio',{'music':True,'sfx':True})
    if not isinstance(audio,dict) or any(type(audio.get(k,True)) is not bool for k in ('music','sfx')):raise ValueError('Opção de som inválida.')
    return {'preset':preset,'brand':cleaned,'burnCaptions':burn,'audio':{'music':audio.get('music',True),'sfx':audio.get('sfx',True)}}

def validate_captions(captions,duration):
    if not isinstance(captions,list) or len(captions)>12000:raise ValueError('Transcrição inválida.')
    result=[];last=-1
    for word in captions:
        if not isinstance(word,dict):raise ValueError('Palavra inválida.')
        a,b=word.get('startMs'),word.get('endMs');text=word.get('text')
        if type(a) not in (int,float) or type(b) not in (int,float) or not math.isfinite(a+b) or not 0<=a<b<=duration*1000+1 or a<last:
            raise ValueError('Corrija os tempos das palavras; use ordem crescente dentro do vídeo.')
        if not isinstance(text,str) or not text.strip() or len(text)>80 or any(ord(c)<32 for c in text):raise ValueError('Cada palavra deve ter de 1 a 80 caracteres.')
        result.append({'startMs':round(a),'endMs':round(b),'text':text.strip(),'timestampMs':round((a+b)/2),'confidence':word.get('confidence')})
        last=a
    return result

def transcribe(source):
    from modelo_camadas_n1 import words_for
    data=probe(source);duration=float(data['format']['duration'])
    words=words_for(source)
    captions=[{'startMs':max(0,round(a*1000)),'endMs':min(round(duration*1000),round(b*1000)),'text':t,'timestampMs':round((a+b)*500),'confidence':None} for a,b,t in words if b>a and a<duration]
    return validate_captions(captions,duration)

def pages(captions):
    groups=[];group=[]
    for w in captions:
        if group and (len(group)>=4 or sum(len(x['text'])+1 for x in group)+len(w['text'])>29 or w['endMs']-group[0]['startMs']>2100 or w['startMs']-group[-1]['endMs']>450):groups.append(group);group=[]
        group.append(w)
    if group:groups.append(group)
    return groups


def cinematic_variant(text):
    """Imagem grande automática ligada à palavra/frase real da fala."""
    t=text.lower()
    if 'chatgpt' in t or 'ferramenta' in t:return 'tool'
    if any(k in t for k in ('comentou','compartilhou','ninguém','ninguem')):return 'storyboard'
    if 'cinco posts' in t or ('instagram' in t and 'crie' in t):return 'search'
    if any(k in t for k in ('público','publico','dúvida','duvida','dificuldade')):return 'storyboard'
    if 'me segue' in t or 'seguir' in t and 'prática' in t:return 'comment'
    if any(k in t for k in ('diferença','diferenca','antes','depois')):return 'before-after'
    return None

def build_plan(duration,captions,config,reference_profile=None):
    cfg=settings(config);preset=PRESETS[cfg['preset']];captions=validate_captions(captions,duration)
    groups=pages(captions);events=[];cues=[];last_end=-1;last_start=-10
    pro=cfg['preset']=='impacto'
    cinematic=cfg['preset']=='autoridade'
    # O ritmo medido apenas regula a frequência; não importa palavras, imagens ou marcas da referência.
    rhythm=max(2.8,min(6.5,float((reference_profile or {}).get('ritmo',4))))
    hook=' '.join(w['text'] for w in (groups[0] if groups else []))
    hook_scene=None
    if pro and hook and duration>=1:
        hook_end=min(duration,2.1)
        hook_scene={'id':'hook','kind':'hook','effect':'hook-slam','start':0,'end':hook_end,'title':hook,
                    'zoom':1.14,'entryFrames':6,'exitFrames':7,'flashFrames':5,
                    'layers':['original-video','hook-title','flash','karaoke','original-voice']}
        cues.append({'time':1/30,'kind':'impact','pan':0})
        last_end=hook_end;last_start=0
    elif cinematic and hook and duration>=1:
        hook_end=min(duration,2.45)
        hook_scene={'id':'authority-opening','kind':'authority-opening','effect':'cinematic-opening','start':0,'end':hook_end,'title':hook,
                    'zoom':1.045,'entryFrames':14,'exitFrames':12,'flashFrames':0,
                    'layers':['original-video','editorial-split','outline-title','brand-signature','karaoke','original-voice']}
        cues.append({'time':8/30,'kind':'whoosh','pan':0})
        last_end=hook_end;last_start=0
    for i,g in enumerate(groups):
        if i%preset['every'] and i!=0:continue
        numeric=next((w for w in g if re.fullmatch(r'\d{1,5}[%.,]?\d*',w['text'].strip('!?:;'))),None)
        word=numeric or max((w for w in g if w['text'].lower().strip('.,!?') not in STOP),key=lambda w:len(w['text']),default=g[0])
        start=round(word['startMs']/1000*30)/30
        if start<last_end+.25 or start-last_start<rhythm*(.38 if cinematic else .6):continue
        end=min(duration,start+(1.35 if pro else 2.05 if cinematic else 1.7))
        if end-start<.2:continue
        number=re.fullmatch(r'(\d{1,5})([%.,]?\d*)',word['text'].strip('!?:;'))
        kind='number' if number else 'word' if not events or len(events)%2==0 else 'card'
        title=word['text'].strip('.,!?') if kind!='card' else ' '.join(w['text'] for w in g)
        # Impacto Pro alterna plano fechado e médio. Os outros presets mantêm o zoom contido original.
        zoom=(1.18 if len(events)%2==0 else 1.10) if pro else (1.075 if len(events)%2==0 else 1.04) if cinematic else preset['zoom']
        effect=({'word':'word-slam','card':'card-check','number':'number-count'}[kind] if pro else
                {'word':'authority-word','card':'authority-step','number':'authority-number'}[kind] if cinematic else 'standard')
        step=sum(1 for event in events if event['kind']=='card')+1 if cinematic and kind=='card' else None
        group_text=' '.join(w['text'] for w in g)
        variant=cinematic_variant(group_text) if cinematic else None
        if variant in ('tool','search','comment') and kind!='number':kind='card'
        camera=('push-in' if len(events)%3==0 else 'pan-right' if len(events)%3==1 else 'pan-left') if cinematic else None
        event={'id':'event-'+str(i),'kind':kind,'effect':effect,'start':start,'end':end,'title':title,'value':int(number[1]) if number else None,'suffix':number[2] if number else '',
               'zoom':zoom,'punchIn':pro or cinematic,'entryFrames':6 if pro else 12 if cinematic else 8,'exitFrames':6 if pro else 10 if cinematic else 8,
               'step':step,'variant':variant,'camera':camera,'proofText':title if cinematic else None,
               'layers':['original-video','editorial-split','receipt-card','karaoke','original-voice'] if cinematic else ['original-video','motion-graphic','karaoke','original-voice']}
        events.append(event)
        cue_kind='whoosh' if kind=='card' else 'impact' if pro and kind=='word' else 'pop'
        cues.append({'time':start,'kind':cue_kind,'pan':0})
        if kind=='card':cues.append({'time':round((start+(14 if cinematic else 8)/30)*30)/30,'kind':'pop','pan':0})
        if kind=='number':
            for n in range(1,5):
                when=round((start+n*.11)*30)/30
                if when<end:cues.append({'time':when,'kind':'tick','pan':0})
        last_end=end;last_start=start
    if cinematic and events:
        checklist=[]
        for event in events:
            if event['title'] not in checklist:checklist.append(event['title'])
            if len(checklist)==3:break
        card_events=[event for event in events if event['kind']=='card']
        target=card_events[-1] if card_events else events[-1]
        target['checklistItems']=checklist
    cues=sorted(cues,key=lambda cue:cue['time'])
    plan={**cfg,'compositionId':'VISIONPro','templateId':'vision-impacto-pro-v2' if pro else 'vision-autoridade-cinematografica-editorial-v4-imagens-grandes' if cinematic else 'vision-pro-v1','duration':duration,'fps':30,'width':1080,'height':1920,
          'words':[{'start':w['startMs']/1000,'end':w['endMs']/1000,'text':w['text']} for w in captions],
          'captions':captions,'pages':groups,'scenes':events,'hookScene':hook_scene,
          'progressBar':bool(pro and duration>30),
          'cinematic':cinematic,'captionStyle':'clean' if cinematic else 'impact' if pro else 'standard',
          'brandIntro':bool((pro or cinematic) and (cfg['brand'].get('name') or cfg['brand'].get('signature'))),
          'audioCues':cues,'hook':hook,'grade':preset['grade'],
          'safeZone':{'left':90,'right':180,'top':220,'bottom':360},'referenceRhythm':rhythm,
          'limitations':['Preset autoral guiado pela fala e pelo ritmo medido da referência. Não reconstrói todos os efeitos de qualquer referência.',
                         'Imagens grandes são desenhadas localmente a partir da fala: celular social, perfil, comentário, compartilhar, seguir, livro 2D/3D, mini vídeo de exemplo, cartaz de filme, especialista, checklist e palavra gigante. Sem capa real, logo oficial, print real ou prova inventada.',
                         'Isolamento do rosto por recorte depende de recurso local de remoção de fundo disponível na ponte; sem ele, usa janela limpa arredondada com zoom e rosto livre. A fala e o arquivo original são preservados.']}
    return plan

def srt(captions):
    def stamp(ms):
        n=round(ms);return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
    return '\n\n'.join(f'{i+1}\n{stamp(g[0]["startMs"])} --> {stamp(g[-1]["endMs"])}\n'+ ' '.join(w['text'] for w in g) for i,g in enumerate(pages(captions)))+'\n'

def edit(source,target,config,profile=None):
    source,target=validate_output(source,target);duration=float(probe(source)['format']['duration'])
    captions=config.get('captions')
    if captions is None:captions=transcribe(source)
    plan=build_plan(duration,captions,config,profile)
    root=ROOT/'remotion'
    with tempfile.TemporaryDirectory(prefix='vision_pro_') as tmp:
        manifest=Path(tmp)/'plan.json';manifest.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf-8')
        subprocess.run(['node',str(root/'render.mjs'),str(source),str(manifest),str(target)],cwd=root,check=True,timeout=7200)
    target.with_suffix('.modelo.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    from sonorizacao_n1 import apply_audio
    sound=[]
    if plan['audio']['music']:sound.append('musica '+PRESETS[plan['preset']]['music'])
    if plan['audio']['sfx']:sound.append('efeitos sonoros')
    if sound:apply_audio(target,', '.join(sound))
    target.with_suffix('.srt').write_text(srt(plan['captions']),encoding='utf-8')
    cover_time=min(max(0,duration-.04),plan['scenes'][0]['start']+.4 if plan['scenes'] else duration/2)
    subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-ss',str(cover_time),'-i',str(target),'-frames:v','1','-update','1',str(target.with_suffix('.jpg'))],check=True,timeout=120)
    return plan
