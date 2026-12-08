"""Modelo em camadas inspirado na referência selecionada, com dados do próprio bruto."""
from pathlib import Path
import argparse
import colorsys
import hashlib
import json
import shutil
import subprocess
import tempfile
import unicodedata
from midia_n1 import validate_output,probe,transcribe
from estilo_referencia_n1 import analyze_references
from instrucoes_n1 import validate,prepare

ROOT=Path(__file__).resolve().parent


def build_plan(duration,words,profile,instructions='',preview_seconds=None,render_scale=1):
    instructions=prepare(instructions,'professional',len(profile.get('referencias',[])))['instructions']
    opts=validate(instructions)
    if preview_seconds is not None and not 0<float(preview_seconds)<=duration:raise ValueError('Duração da prévia inválida.')
    if render_scale not in (.5,1):raise ValueError('Escala de prévia inválida.')
    template=json.loads((ROOT/'remotion/templates/comparacao-profissional.json').read_text(encoding='utf-8'))
    r,g,b=[int(profile['destaque'][i:i+2],16)/255 for i in (0,2,4)]
    h,s,v=colorsys.rgb_to_hsv(r,g,b);rgb=colorsys.hsv_to_rgb(h,max(.6,s),max(.9,v))
    template['accent']='#'+''.join(f'{round(value*255):02X}' for value in rgb)
    template['cycleSeconds']=float(profile['referencias'][0]['duracao'])
    template['zoomStrength']=max(.012,min(.045,float(profile['zoom_max'])-1))
    template['zoom']=bool(opts&{'zoom','cinema'});template['graphics']='motion' in opts
    tokens=[str(word[2]).strip('.,!?').upper() for word in words]
    template['topicText']=next((token for token in tokens if any(term in unicodedata.normalize('NFKD',token).lower() for term in ('conteud','chat','curso','video','estrateg','pessoa'))),tokens[0] if tokens else 'Sua mensagem')
    end=float(preview_seconds or duration)
    captions=[{'text':str(text),'startMs':round(start*1000),'endMs':round(min(finish,end)*1000),
               'timestampMs':round((start+min(finish,end))*500),'confidence':None}
              for start,finish,text in words if start<end and finish>start]
    if preview_seconds is not None:template['cycleSeconds']=end
    return {'compositionId':'N1Professional','duration':end,'source':'input.mp4','words':[{'start':c['startMs']/1000,'end':c['endMs']/1000,'text':c['text']} for c in captions],
            'captions':captions,'template':template,'renderScale':render_scale,
            'referenceProfile':profile,'preview':preview_seconds is not None}


def edit(video,references,output,instructions='',profile=None,preview_seconds=None,render_scale=1,transcript=None):
    source,target=validate_output(video,output)
    paths=[Path(path).resolve() for path in references]
    if not paths:raise ValueError('Selecione uma referência para este modelo.')
    if target in paths:raise ValueError('A saída não pode substituir a referência.')
    style=profile or analyze_references(paths)
    data=probe(source);duration=float(data['format']['duration'])
    if transcript:
        stored=json.loads(Path(transcript).read_text(encoding='utf-8'))
        words=[(c['startMs']/1000,c['endMs']/1000,c['text']) for c in stored]
    else:words=transcribe(source,'small')
    plan=build_plan(duration,words,style,instructions,preview_seconds,render_scale)
    root=ROOT/'remotion'
    if not shutil.which('node') or not (root/'node_modules/@remotion/fonts/package.json').is_file():raise RuntimeError('Atualize as dependências Remotion do projeto.')
    with tempfile.TemporaryDirectory(prefix='n1_professional_') as temporary:
        folder=Path(temporary);manifest=folder/'plan.json';render=folder/'render.mp4'
        manifest.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf-8')
        subprocess.run(['node',str(root/'render.mjs'),str(source),str(manifest),str(render)],cwd=root,check=True,timeout=7200)
        metadata=probe(render);stream=next(s for s in metadata['streams'] if s['codec_type']=='video')
        if (stream['width'],stream['height'])!=(round(1080*render_scale),round(1920*render_scale)):raise ValueError('Resolução incorreta no modelo.')
        if abs(float(metadata['format']['duration'])-plan['duration'])>.3:raise ValueError('Duração incorreta no modelo.')
        if any(s['codec_type']=='audio' for s in data['streams']) and not any(s['codec_type']=='audio' for s in metadata['streams']):raise ValueError('Áudio ausente na exportação.')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(render),'-f','null','-'],check=True)
        shutil.copy2(render,target)
    target.with_suffix('.modelo.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    report={'output':str(target),'template':plan['template']['id'],'preview':plan['preview'],'duration':plan['duration'],
            'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'renderScale':render_scale,
            'layers':['fundo e grade','vídeo principal','bruto sincronizado sem áudio duplicado','legendas','grafismos','rótulos e marca'],
            'limitations':['Adaptação de estrutura e linguagem visual, sem copiar os atores ou a marca da referência.','Gráficos são vetoriais originais; não há reprodução automática de objetos 3D.']}
    target.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report


def main():
    parser=argparse.ArgumentParser();parser.add_argument('video');parser.add_argument('output');parser.add_argument('--reference',action='append',required=True)
    parser.add_argument('--preview-seconds',type=float);parser.add_argument('--scale',type=float,choices=[.5,1],default=1);parser.add_argument('--transcript')
    args=parser.parse_args();print(json.dumps(edit(args.video,args.reference,args.output,preview_seconds=args.preview_seconds,render_scale=args.scale,transcript=args.transcript),ensure_ascii=False))


if __name__=='__main__':main()
