"""Modelo explícito em camadas para a referência explicativa azul/amarela.

Usa FFmpeg e libass já instalados. Não deduz o layout pela quantidade de rostos.
Reconhece a primeira referência pelo conteúdo; mantém o áudio e a duração do bruto.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import tempfile
import unicodedata

from midia_n1 import probe, transcribe, validate_output
from instrucoes_n1 import prepare, validate

TEMPLATE = Path(__file__).resolve().parent / 'templates/infografico-azul-amarelo.json'


def template():
    return json.loads(TEMPLATE.read_text(encoding='utf-8'))


def matched_model(references):
    if not references:
        return None
    with Path(references[0]).open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    model = template()
    return model if digest == model['referenceSha256'] else None


def describe_plan(plan, digest):
    model = template()
    if plan['engine'] != 'reference' or digest != model['referenceSha256']:
        return plan
    plan = dict(plan)
    plan.update(model=model['id'], applied=[
        'Composição explicativa: área azul, cartões, títulos e diagramas por cena',
        'Textos ligados à transcrição do bruto e legendas sincronizadas',
        'Apresentador na parte inferior e voz original contínua'], warnings=[
        'Adapta o estilo ao assunto do bruto; não copia números, marcas ou falas de terceiros.',
        'Mantém a duração e o nível original do áudio; não adiciona música.'])
    return plan


def normalized(text):
    return re.sub(r'[^a-z0-9 ]', '', ''.join(c for c in unicodedata.normalize('NFKD', str(text).lower()) if not unicodedata.combining(c)))


def build_plan(duration, words, instructions=''):
    if not math.isfinite(duration) or duration < .3:
        raise ValueError('O modelo explicativo precisa de pelo menos 0,3 segundo de vídeo.')
    model = template()
    opts = validate(prepare(instructions, 'reference', 1)['instructions'])
    clean = []
    for start, end, text in words:
        if not all(math.isfinite(v) for v in (start, end)) or start < 0 or end <= start:
            raise ValueError('Marcação de fala inválida.')
        if start < duration and str(text).strip():
            clean.append({'start': float(start), 'end': min(float(end), duration), 'text': str(text).strip()})
    clean.sort(key=lambda w: w['start'])
    tokens = [normalized(w['text']) for w in clean]
    anchors = []
    for scene in model['sourceScenes']:
        phrase = normalized(scene['anchor']).split()
        i = next((i for i in range(len(tokens)-len(phrase)+1) if tokens[i:i+len(phrase)] == phrase), None)
        anchors.append(clean[i]['start'] if i is not None else None)
    # O roteiro sobre IA só entra quando todas as âncoras existem e estão em ordem.
    authored = bool(clean and all(t is not None for t in anchors) and all(b > a for a, b in zip(anchors, anchors[1:])))
    if authored:
        starts = [0.0, *anchors[1:]]
        scenes = [dict(s) for s in model['sourceScenes']]
        corrected = []; i = 0
        while i < len(clean):
            if [normalized(w['text']) for w in clean[i:i+3]] == ['chat', 'e', 'repetir']:
                corrected.append({'start': clean[i]['start'], 'end': clean[i+2]['end'], 'text': 'ChatGPT'})
                i += 3
            else:
                corrected.append(clean[i]); i += 1
        clean = corrected
    else:
        # Outros assuntos recebem extratos da própria fala, sem métricas ou afirmações inventadas.
        count = max(1, min(24, math.ceil(duration/6)))
        starts = [i*duration/count for i in range(count)]
        scenes = []
        for i, start in enumerate(starts):
            end = starts[i+1] if i+1 < count else duration
            actual = [w['text'] for w in clean if start <= w['start'] < end]
            text = ' '.join(actual[:14])
            scenes.append({'kind': 'quote', 'label': f'TRECHO {i+1:02}', 'title': text or 'Acompanhe o vídeo', 'detail': 'Trecho da fala original' if text else ''})
    for i, scene in enumerate(scenes):
        scene.update(id=f'scene-{i+1:02}', start=round(starts[i], 3), end=round(starts[i+1] if i+1 < len(starts) else duration, 3))
        scene['layers'] = [{'type': kind, 'start': scene['start'], 'end': scene['end']} for kind in ('presenter+original-audio', 'graphic-stage', scene['kind'], 'word-captions')]
    palette = dict(model['palette'])
    if re.search(r'\blaranja\b', normalized(instructions)):
        palette['accent'] = 'F28C28'
    return {'compositionId': 'N1Infographic', 'templateId': model['id'], 'referenceSha256': model['referenceSha256'],
            'duration': duration, 'palette': palette, 'scenes': scenes, 'words': clean,
            'authoredScript': authored, 'features': {'motion': 'motion' in opts},
            'timingPolicy': 'Âncoras da própria fala' if authored else 'Extratos da fala em intervalos regulares; sem interpretação semântica por IA',
            'audioPolicy': 'Voz original contínua, sem cortes ou normalização',
            'limitations': ['Composição autoral adaptada à referência; não é uma cópia quadro a quadro.',
                            'Outras referências sem modelo continuam usando adaptação por medidas visuais.']}


def stamp(seconds):
    value = max(0, round(seconds*100))
    h, value = divmod(value, 360000); m, value = divmod(value, 6000); s, c = divmod(value, 100)
    return f'{h}:{m:02}:{s:02}.{c:02}'


def color(rgb):
    return rgb[4:6] + rgb[2:4] + rgb[:2]


def safe(text):
    return str(text).replace('\\', ' ').replace('{', '(').replace('}', ')').replace('\n', ' ')


def wrap(text, limit):
    lines = []; line = ''
    for word in safe(text).split():
        if line and len(line)+len(word)+1 > limit:
            lines.append(line); line = word
        else:
            line = (line+' '+word).strip()
    if line: lines.append(line)
    return r'\N'.join(lines)


def make_ass(plan):
    p = plan['palette']; events = []
    def event(layer, start, end, value):
        if end > start:
            events.append(f'Dialogue: {layer},{stamp(start)},{stamp(end)},Default,,0,0,0,,{value}')
    def box(scene, x, y, w, h, rgb, layer=1, delay=0, radius=18):
        r = min(radius, w/2, h/2); k = .55228475*r
        path = f'm {r} 0 l {w-r} 0 b {w-r+k} 0 {w} {r-k} {w} {r} l {w} {h-r} b {w} {h-r+k} {w-r+k} {h} {w-r} {h} l {r} {h} b {r-k} {h} 0 {h-r+k} 0 {h-r} l 0 {r} b 0 {r-k} {r-k} 0 {r} 0'
        motion = r'\fad(120,80)' if plan['features']['motion'] else ''
        event(layer, min(scene['end'],scene['start']+delay), scene['end'], f'{{\\an7\\pos({x},{y})\\bord0\\shad0\\c&H{color(rgb)}&{motion}\\p1}}{path}')
    def text(scene, value, x, y, size, rgb, layer=3, delay=0, align=8, limit=34):
        motion = r'\fad(140,80)' if plan['features']['motion'] else ''
        tags = f'\\an{align}\\pos({x},{y})\\fs{int(size)}\\c&H{color(rgb)}&\\bord0\\shad0{motion}'
        event(layer, min(scene['end'],scene['start']+delay), scene['end'], '{'+tags+'}'+wrap(value,limit))
    for scene in plan['scenes']:
        box(scene, 70, 40, 940, 66, p['blue'], radius=33)
        text(scene, scene['label'], 540, 52, 31, p['accent'], limit=44)
        kind = scene['kind']
        if kind in ('question', 'quote'):
            box(scene, 70, 143, 940, 300, p['card'])
            box(scene, 108, 171, 135, 40, p['accent'], layer=2, radius=20)
            text(scene, 'PERGUNTA' if kind == 'question' else 'NA PRÁTICA', 175, 178, 21, p['ink'], layer=4, limit=15)
            # Reduz a fonte de extratos longos para que o cartão nunca invada o apresentador.
            value = scene['title']; size = 57 if len(value) < 85 else 42
            text(scene, value, 120, 239, size, p['ink'], align=7, limit=27 if size==57 else 37)
            text(scene, scene.get('detail',''), 540, 487, 36, p['card'], delay=.25, limit=42)
        elif kind == 'headline':
            text(scene, scene['title'], 540, 195, 70, p['card'], limit=23)
            box(scene, 380, 410, 320, 7, p['accent'], delay=.15, radius=3)
            text(scene, scene.get('detail',''), 540, 466, 39, p['accent'], delay=.22, limit=38)
        elif kind == 'flow':
            text(scene, scene['title'], 540, 148, 49, p['card'], limit=34)
            items = scene.get('items', [])[:3]
            for i, value in enumerate(items):
                x = 65+i*330
                box(scene, x, 300, 290, 185, p['blue'], delay=.12*i)
                box(scene, x+112, 266, 66, 66, p['accent'], layer=2, delay=.12*i, radius=33)
                text(scene, str(i+1), x+145, 279, 34, p['ink'], layer=4, delay=.12*i)
                text(scene, value, x+145, 355, 34, p['card'], delay=.12*i, limit=14)
                if i < len(items)-1: text(scene, '›', x+310, 353, 56, p['accent'], delay=.12*i, limit=2)
        elif kind == 'compare':
            text(scene, scene['title'], 540, 148, 48, p['card'], limit=34)
            for i, value in enumerate(scene.get('items', [])[:2]):
                x = 65+i*500
                box(scene, x, 295, 450, 220, p['blue'] if i == 0 else p['card'], delay=.16*i)
                text(scene, 'ANTES' if i == 0 else 'DEPOIS', x+225, 319, 26, p['muted'] if i == 0 else p['ink'], delay=.16*i)
                text(scene, value, x+225, 385, 42, p['card'] if i == 0 else p['ink'], delay=.16*i, limit=19)
        else:
            text(scene, scene['title'], 540, 139, 49, p['card'], limit=34)
            for i, value in enumerate(scene.get('items', [])[:3]):
                y = 267+i*94
                box(scene, 90, y, 900, 78, p['blue'], delay=.1*i)
                box(scene, 108, y+14, 50, 50, p['accent'], layer=2, delay=.1*i, radius=25)
                text(scene, str(i+1), 133, y+21, 27, p['ink'], layer=4, delay=.1*i)
                text(scene, value, 190, y+19, 35, p['card'], align=7, delay=.1*i, limit=38)
    words = plan['words']; groups = []; group = []
    for word in words:
        candidate = ' '.join(w['text'] for w in group+[word])
        if group and (len(candidate)>37 or word['start']-group[-1]['end']>.45 or len(group)>=5):
            groups.append(group); group=[]
        group.append(word)
        if re.search(r'[.!?]$', word['text']): groups.append(group); group=[]
    if group: groups.append(group)
    for group in groups:
        value = wrap(' '.join(w['text'] for w in group), 25)
        event(8, group[0]['start'], group[-1]['end'], f'{{\\an2\\pos(540,1735)\\fs54\\c&H{color(p["card"])}&\\3c&H000000&\\bord4\\shad1}}'+value)
    header = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,54,&H00FFFFFF,&H00FFFFFF,&H00102436,&H80000000,-1,0,0,0,100,100,0,0,1,0,0,8,50,50,50,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    return header+'\n'.join(events)+'\n'


def face_crop(source, width, height):
    """Uma janela fixa com espaço acima dos rostos amostrados, sem zoom oscilante."""
    import cv2
    capture = cv2.VideoCapture(str(source)); top = []
    detector = cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    duration = float(probe(source)['format']['duration'])
    try:
        for fraction in (.03,.22,.44,.66,.88):
            capture.set(cv2.CAP_PROP_POS_MSEC, duration*fraction*1000)
            ok, frame = capture.read()
            if not ok: continue
            scale = 320/frame.shape[1]
            small = cv2.resize(frame, (320, round(frame.shape[0]*scale)))
            faces = detector.detectMultiScale(cv2.cvtColor(small,cv2.COLOR_BGR2GRAY),1.12,4,minSize=(24,24))
            if len(faces): top.append(min(float(y)/scale for x,y,w,h in faces))
    finally:
        capture.release()
    crop_height = min(height, width*1280/1080)
    y = min(top)-height*.09 if top else (height-crop_height)/2
    return max(0, min(height-crop_height, y))


def edit(video, references, output, instructions='', profile=None, transcript=None, render_scale=1):
    source, target = validate_output(video, output)
    model = matched_model(references)
    if not model: raise ValueError('A referência não corresponde ao modelo explicativo azul/amarelo.')
    if target in [Path(p).resolve() for p in references]: raise ValueError('A saída não pode substituir uma referência.')
    if render_scale not in (.5,1): raise ValueError('Escala inválida.')
    data = probe(source)
    if transcript:
        saved = json.loads(Path(transcript).read_text(encoding='utf-8'))
        words = [(w['startMs']/1000,w['endMs']/1000,w['text']) for w in saved]
    else:
        print('Modelo explicativo: transcrevendo a fala para cronometrar as cenas...', flush=True)
        words = transcribe(source,'small')
    plan = build_plan(float(data['format']['duration']), words, instructions)
    video_stream = next(s for s in data['streams'] if s['codec_type']=='video')
    sw, sh = video_stream['width'], video_stream['height']
    source_y = face_crop(source, sw, sh)
    plan['crop'] = {'sourceY':round(source_y,2), 'policy':'Janela fixa com espaço acima dos rostos amostrados; sem recorte de pessoa'}
    width, height = round(1080*render_scale), round(1920*render_scale)
    stage = round(640*render_scale); lower = height-stage
    print(f"Modelo {model['id']}: {len(plan['scenes'])} cenas; {plan['timingPolicy']}",flush=True)
    with tempfile.TemporaryDirectory(prefix='n1_infografico_') as temporary:
        folder = Path(temporary); rendered = folder/'render.mp4'
        (folder/'layers.ass').write_text(make_ass(plan),encoding='utf-8')
        factor = max(width/sw, lower/sh)
        crop_y = min(max(0, round(source_y*factor)), max(0,math.ceil(sh*factor)-lower))
        graph = (f'[0:v]fps=30,scale={width}:{lower}:force_original_aspect_ratio=increase,'
                 f'crop={width}:{lower}:(iw-ow)/2:{crop_y},setsar=1,'
                 f'pad={width}:{height}:0:{stage}:color=0x{plan["palette"]["background"]},ass=layers.ass[v]')
        audio = next((s for s in data['streams'] if s['codec_type']=='audio'), None)
        command = ['ffmpeg','-nostdin','-n','-hide_banner','-loglevel','warning','-i',str(source),
                   '-filter_complex_threads','2','-filter_complex',graph,'-map','[v]','-map','0:a:0?',
                   '-c:v','libx264','-threads','2','-preset','fast','-crf','19','-pix_fmt','yuv420p']
        command += ['-c:a','copy'] if audio and audio.get('codec_name')=='aac' else ['-c:a','aac','-b:a','160k','-ar','48000']
        command += ['-movflags','+faststart',str(rendered)]
        subprocess.run(command,cwd=folder,check=True,timeout=7200)
        result = probe(rendered)
        stream = next(s for s in result['streams'] if s['codec_type']=='video')
        if (stream['width'],stream['height']) != (width,height) or abs(float(result['format']['duration'])-plan['duration'])>.3:
            raise ValueError('Validação de duração/resolução falhou no modelo explicativo.')
        if audio and not any(s['codec_type']=='audio' for s in result['streams']): raise ValueError('A voz original está ausente.')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(rendered),'-f','null','-'],check=True,timeout=7200)
        with target.open('xb') as out, rendered.open('rb') as inp: shutil.copyfileobj(inp,out)
    target.with_suffix('.modelo.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    with source.open('rb') as stream: source_hash = hashlib.file_digest(stream,'sha256').hexdigest()
    report = {'output':str(target),'motor':'FFmpeg + ASS · composição explicativa','template':model['id'],
              'scenes':len(plan['scenes']),'duration':plan['duration'],'authoredScript':plan['authoredScript'],
              'timing':plan['timingPolicy'],'audio':plan['audioPolicy'],'reference_sha256':model['referenceSha256'],
              'source_sha256':source_hash,'limitations':plan['limitations']}
    target.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('video'); parser.add_argument('output')
    parser.add_argument('--reference',action='append',required=True)
    parser.add_argument('--transcript'); parser.add_argument('--scale',type=float,default=1)
    args=parser.parse_args()
    print(json.dumps(edit(args.video,args.reference,args.output,transcript=args.transcript,render_scale=args.scale),ensure_ascii=False))
