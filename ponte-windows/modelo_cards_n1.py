"""Modelo explícito da referência clara/escura, com janela e avatar circular.

Adapta a linguagem visual ao texto do bruto. Não copia marcas, estatísticas ou
falas da referência, nem promete segmentação automática do corpo da pessoa.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import tempfile
import cv2
import numpy as np
from midia_n1 import probe,transcribe,validate_output
from modelo_infografico_n1 import build_plan as speech_plan,face_crop,stamp,color,safe,wrap

TEMPLATE=Path(__file__).resolve().parent/'templates/cards-claro-escuro.json'


def template():return json.loads(TEMPLATE.read_text(encoding='utf-8'))


def matched_model(references):
    if not references:return None
    with Path(references[0]).open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    model=template()
    return model if digest==model['referenceSha256'] else None


def build_plan(duration,words,instructions=''):
    model=template();plan=speech_plan(duration,words,instructions)
    plan.update(compositionId='N1ReferenceCards',templateId=model['id'],referenceSha256=model['referenceSha256'],palette=model['palette'])
    for i,scene in enumerate(plan['scenes']):
        scene['layout']=model['layouts'][i] if plan['authoredScript'] else ('card-light' if i%3==0 else 'bubble-dark-right' if i%3==1 else 'bubble-light-left')
        scene['excerpt']=' '.join(w['text'] for w in plan['words'] if scene['start']<=w['start']<scene['end'])[:145]
        scene['layers']=[{'type':kind,'start':scene['start'],'end':scene['end']} for kind in ('original-audio',scene['layout'],'animated-'+scene['kind'],'phrase-captions')]
    plan['limitations']=['Recria a composição clara/escura com cartões e apresentador em janela/círculo; não é cópia pixel a pixel.',
                          'Mantém o fundo original dentro da janela; não recorta cabelo/corpo por inteligência artificial.',
                          'Textos e diagramas pertencem ao assunto do bruto; não transplanta marcas ou números da referência.']
    return plan


def describe_plan(plan,digest):
    model=template()
    if plan['engine']!='reference' or digest!=model['referenceSha256']:return plan
    return {**plan,'model':model['id'],'applied':['Modelo claro/escuro: cenas com apresentador em janela e círculo',
              'Cartões, comparações, listas e títulos ligados à fala do bruto','Legendas sincronizadas e voz original contínua'],
              'warnings':['O modelo adapta a composição ao assunto do bruto, sem copiar dados ou marcas de terceiros.',
                          'O fundo do bruto permanece dentro da janela; não há recorte automático do corpo da pessoa.']}


def masks(folder,scale):
    for name,w,h,r in [('card',900,1140,48),('circle',320,320,160)]:
        w,h,r=round(w*scale),round(h*scale),r*scale
        y,x=np.mgrid[:h,:w].astype(np.float32)
        qx=np.abs(x-(w-1)/2)-(w/2-r);qy=np.abs(y-(h-1)/2)-(h/2-r)
        distance=np.sqrt(np.maximum(qx,0)**2+np.maximum(qy,0)**2)+np.minimum(np.maximum(qx,qy),0)-r
        alpha=np.clip((.5-distance)*255,0,255).astype(np.uint8)
        if not cv2.imwrite(str(folder/(name+'.png')),alpha):raise ValueError('Falha ao criar máscara de composição.')


def make_ass(plan):
    p=plan['palette'];events=[]
    def event(layer,s,e,text):
        if e>s:events.append(f'Dialogue: {layer},{stamp(s)},{stamp(e)},Default,,0,0,0,,{text}')
    def text(scene,value,x,y,size,rgb,limit=30,delay=0,align=8,italic=False):
        motion=(f'\\move({x},{y+16},{x},{y},0,160)\\fad(110,70)' if plan['features']['motion'] else f'\\pos({x},{y})')
        event(4,scene['start']+delay,scene['end'],f'{{\\an{align}{motion}\\fs{size}\\c&H{color(rgb)}&\\bord0\\shad0'+(r'\fnGeorgia\i1' if italic else '')+'}'+wrap(value,limit))
    def rounded(scene,x,y,w,h,rgb,delay=0,r=25,outline=False):
        k=.55228475*r
        shape=f'm {r} 0 l {w-r} 0 b {w-r+k} 0 {w} {r-k} {w} {r} l {w} {h-r} b {w} {h-r+k} {w-r+k} {h} {w-r} {h} l {r} {h} b {r-k} {h} 0 {h-r+k} 0 {h-r} l 0 {r} b 0 {r-k} {r-k} 0 {r} 0'
        motion=r'\fad(110,70)' if plan['features']['motion'] else ''
        fill=f'\\1a&HFF&\\3a&H00&\\3c&H{color(rgb)}&\\bord3' if outline else f'\\c&H{color(rgb)}&\\bord0'
        event(2,scene['start']+delay,scene['end'],f'{{\\an7\\pos({x},{y})\\shad0{fill}{motion}\\p1}}'+shape)
    for scene in plan['scenes']:
        layout=scene['layout'];dark='dark' in layout;ink='FFFFFF' if dark or layout=='full' else p['ink'];card='17291E' if dark else 'FFFFFF'
        if layout=='full':
            text(scene,scene['label'],540,100,28,p['accent'],limit=45)
            text(scene,scene['title'],540,175,62,'FFFFFF',limit=27)
            continue
        bubble=layout.startswith('bubble')
        if bubble:
            left=layout.endswith('left');cx=80 if left else 680;tx=470 if left else 80
            rounded(scene,cx,230,320,320,p['accent'],r=160,outline=True)
            text(scene,scene['label'],tx,195,23,p['accent'],limit=27,align=7)
            text(scene,scene['title'],tx,265,52,ink,limit=18,align=7)
            top=730
        else:
            if not plan.get('presenter_cutout'):rounded(scene,90,730,900,1140,p['accent'],r=48,outline=True)
            text(scene,scene['label'],540,95,27,p['accent'],limit=45)
            text(scene,scene['title'],540,170,76,ink,limit=23)
            top=440
        kind=scene['kind'];items=scene.get('items',[])
        if kind in ('flow','checklist'):
            if bubble:
                for i,value in enumerate(items[:3]):
                    y=top+i*155;delay=i*(.12 if kind=='flow' else .1)
                    rounded(scene,70,y,940,125,card,delay)
                    rounded(scene,100,y+28,64,64,p['accent'],delay,r=32)
                    text(scene,str(i+1),132,y+40,34,'FFFFFF',delay=delay)
                    text(scene,value,200,y+39,43,ink,limit=29,delay=delay,align=7)
            else:
                for i,value in enumerate(items[:3]):
                    x=65+i*330;delay=i*.12
                    rounded(scene,x,top,290,170,card,delay)
                    text(scene,str(i+1),x+145,top+14,37,p['accent'],delay=delay)
                    text(scene,value,x+145,top+77,34,ink,limit=14,delay=delay)
        elif kind=='compare':
            if bubble:
                for i,value in enumerate(items[:2]):
                    y=top+i*270;delay=.16*i
                    rounded(scene,70,y,940,215,card,delay)
                    text(scene,'ANTES' if i==0 else 'DEPOIS',115,y+28,25,p['accent'],delay=delay,align=7)
                    text(scene,value,115,y+83,52,ink,limit=30,delay=delay,align=7)
            else:
                for i,value in enumerate(items[:2]):
                    x=70+i*500;delay=.16*i
                    rounded(scene,x,top,440,205,card,delay)
                    text(scene,'ANTES' if i==0 else 'DEPOIS',x+220,top+23,24,p['accent'],delay=delay)
                    text(scene,value,x+220,top+83,39,ink,limit=18,delay=delay)
        elif bubble:
            value=scene.get('detail') or scene['excerpt']
            rounded(scene,70,top,940,330,card)
            text(scene,'SEU CONTEÚDO',110,top+28,25,p['accent'],align=7)
            text(scene,value,110,top+100,49,ink,limit=33,align=7)
        else:
            text(scene,scene.get('detail',''),540,520,40,p['accent'],limit=36,italic=True)
    group=[];groups=[]
    for word in plan['words']:
        if group and (len(' '.join(w['text'] for w in group+[word]))>30 or len(group)>=4 or word['start']-group[-1]['end']>.4):groups.append(group);group=[]
        group.append(word)
        if word['text'].endswith(('.','?','!')):groups.append(group);group=[]
    if group:groups.append(group)
    for group in groups:
        s,e=group[0]['start'],group[-1]['end'];scene=next((scene for scene in plan['scenes'] if scene['start']<=s<scene['end']),plan['scenes'][-1])
        on_video=scene['layout'].startswith('card') or scene['layout']=='full';rgb='FFFFFF' if on_video or 'dark' in scene['layout'] else p['ink']
        outline=r'\3c&H000000&\bord3\shad1' if on_video else r'\bord0\shad0'
        motion=r'\fscx96\fscy96\t(0,120,\fscx100\fscy100)' if plan['features']['motion'] else ''
        event(8,s,e,f'{{\\an2\\pos(540,1660)\\fs58\\c&H{color(rgb)}&{outline}{motion}}}'+wrap(' '.join(w['text'] for w in group),23))
    return '''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,58,&H00FFFFFF,&H00FFFFFF,&H00141914,&H80000000,-1,0,0,0,100,100,0,0,1,0,0,8,50,50,50,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''+ '\n'.join(events)+'\n'


def edit(video,references,output,instructions='',profile=None,transcript=None,render_scale=1):
    source,target=validate_output(video,output);model=matched_model(references)
    if not model:raise ValueError('A referência não corresponde ao modelo claro/escuro.')
    if target in [Path(p).resolve() for p in references]:raise ValueError('Não substitua a referência.')
    if render_scale not in (.5,1):raise ValueError('Escala inválida.')
    data=probe(source);duration=float(data['format']['duration'])
    if transcript:
        saved=json.loads(Path(transcript).read_text('utf-8'));words=[(w['startMs']/1000,w['endMs']/1000,w['text']) for w in saved]
    else:
        print('Modelo claro/escuro: transcrevendo a própria fala para marcar cenas...',flush=True);words=transcribe(source,'small')
    plan=build_plan(duration,words,instructions);stream=next(s for s in data['streams'] if s['codec_type']=='video');sw,sh=stream['width'],stream['height']
    scale=render_scale;W,H=round(1080*scale),round(1920*scale);cw,ch=round(900*scale),round(1140*scale);B=round(320*scale)
    y=face_crop(source,sw,sh);crop_h=min(sh,int(sw*1140/900)//2*2);crop_y=int(max(0,min(sh-crop_h,y)))//2*2
    square=min(sw,sh)//2*2;square_y=int(max(0,min(sh-square,y-40)))//2*2
    def flags(predicate):return '+'.join(f'between(t,{s["start"]:.3f},{s["end"]:.3f})' for s in plan['scenes'] if predicate(s['layout'])) or '0'
    print(f"Modelo {model['id']}: {len(plan['scenes'])} cenas; {plan['timingPolicy']}",flush=True)
    with tempfile.TemporaryDirectory(prefix='vision_cards_') as tmp:
        folder=Path(tmp);masks(folder,scale);(folder/'cards.ass').write_text(make_ass(plan),'utf-8');render=folder/'render.mp4'
        graph=(f'[0:v]fps=30,split=3[f][c][b];[f]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1[full];'
               f'[c]crop={sw}:{crop_h}:0:{crop_y},scale={cw}:{ch},setsar=1,format=rgba[cardrgb];[cardrgb][1:v]alphamerge=shortest=1[card];'
               f'[b]crop={square}:{square}:(iw-ow)/2:{square_y},scale={B}:{B},setsar=1,format=rgba[brgb];[brgb][2:v]alphamerge=shortest=1,split=2[left][right];'
               f'color=c=0xFAFAF8:s={W}x{H}:r=30:d={duration}[bg];[bg]drawbox=x=0:y=0:w=iw:h=ih:color=0x07170D:t=fill:enable=\'{flags(lambda x:"dark" in x)}\'[canvas];'
               f'[canvas][full]overlay=0:0:shortest=1:enable=\'{flags(lambda x:x=="full")}\'[v1];'
               f'[v1][card]overlay={round(90*scale)}:{round(730*scale)}:shortest=1:enable=\'{flags(lambda x:x.startswith("card"))}\'[v2];'
               f'[v2][left]overlay={round(80*scale)}:{round(230*scale)}:shortest=1:enable=\'{flags(lambda x:x.endswith("left"))}\'[v3];'
               f'[v3][right]overlay={round(680*scale)}:{round(230*scale)}:shortest=1:enable=\'{flags(lambda x:x.endswith("right"))}\',ass=cards.ass[v]')
        audio=next((s for s in data['streams'] if s['codec_type']=='audio'),None)
        command=['ffmpeg','-nostdin','-n','-hide_banner','-loglevel','warning','-i',str(source),'-loop','1','-framerate','30','-i',str(folder/'card.png'),'-loop','1','-framerate','30','-i',str(folder/'circle.png'),'-filter_complex_threads','2','-filter_complex',graph,'-map','[v]','-map','0:a:0?','-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p']
        command+=['-c:a','copy'] if audio and audio.get('codec_name')=='aac' else ['-c:a','aac','-b:a','160k']
        command+=['-t',str(duration),'-movflags','+faststart',str(render)]
        subprocess.run(command,cwd=folder,check=True,timeout=7200)
        rendered=probe(render);v=next(s for s in rendered['streams'] if s['codec_type']=='video')
        if (v['width'],v['height'])!=(W,H) or abs(float(rendered['format']['duration'])-duration)>.3:raise ValueError('Duração/resolução do modelo de cartões inválida.')
        if audio and not any(s['codec_type']=='audio' for s in rendered['streams']):raise ValueError('Voz ausente.')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(render),'-f','null','-'],check=True,timeout=7200)
        with target.open('xb') as out,render.open('rb') as inp:shutil.copyfileobj(inp,out)
    plan['crop']={'cardY':crop_y,'circleY':square_y,'policy':'Janela fixa com referência nos rostos; sem segmentação do corpo'}
    target.with_suffix('.modelo.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf-8')
    report={'output':str(target),'motor':'FFmpeg + ASS · cartões claros/escuros','template':model['id'],'scenes':len(plan['scenes']),'timing':plan['timingPolicy'],'duration':duration,'reference_sha256':model['referenceSha256'],'limitations':plan['limitations']}
    target.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8');return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('video');parser.add_argument('output');parser.add_argument('--reference',action='append',required=True);parser.add_argument('--transcript');parser.add_argument('--scale',type=float,default=1)
    args=parser.parse_args();print(json.dumps(edit(args.video,args.reference,args.output,transcript=args.transcript,render_scale=args.scale),ensure_ascii=False))
