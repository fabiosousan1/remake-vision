import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

LOCAL = {"edicao", "legendas", "cortes", "referencias"}
CLOUD = {"gerar_video", "gerar_imagem", "gerar_3d"}

def route(task):
    if task in LOCAL:
        return {"task":task,"engine":"local","available":bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),"cloud_cost":0}
    if task in CLOUD:
        return {"task":task,"engine":"cloud","available":False,"reason":"Provedor ainda nao configurado"}
    raise ValueError("Tarefa desconhecida")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=sorted(LOCAL|CLOUD))
    p.add_argument("--video")
    p.add_argument("--edit-plan")
    p.add_argument("--saida")
    p.add_argument("--instructions",default="")
    p.add_argument("--engine",choices=['basic','custom','remotion','reference','professional','vision'],default='custom')
    p.add_argument('--reference',action='append',default=[])
    p.add_argument('--reference-profile')
    p.add_argument('--search')
    p.add_argument('--goal',choices=['Alcance / viral','Engajamento','Autoridade','Vendas'],default='Alcance / viral')
    p.add_argument('--reference-format',choices=['Auto','Reels','Stories','Carrosséis','Vídeo'],default='Auto')
    p.add_argument("--sem-legendas",action='store_true')
    a=p.parse_args()
    status=route(a.task)
    print(json.dumps(status,ensure_ascii=False),flush=True)
    if not status["available"]:
        return 2
    root=Path(__file__).resolve().parent
    if a.task=="referencias":
        if a.search:
            subprocess.run([sys.executable,str(root/'referencias_sociais_n1.py'),'--search',a.search],check=True)
        elif a.reference:
            subprocess.run([sys.executable,str(root/'referencias_sociais_n1.py'),*a.reference,'--analyze','--goal',a.goal,'--format',a.reference_format],check=True)
        else:subprocess.run([sys.executable,str(root/"analisador_referencias_n1.py")],check=True)
    elif a.task in {'edicao','cortes','legendas'}:
        if not a.video or not a.saida: p.error("Informe --video e --saida")
        from midia_n1 import validate_output
        source, target = validate_output(a.video, a.saida)
        if a.task == 'legendas':
            from editor_n1 import transcribe, duration, captions
            import tempfile
            with tempfile.TemporaryDirectory(prefix='n1_legendas_') as temporary:
                subs = Path(temporary)/'legendas.srt'
                captions(transcribe(source,'tiny'),[(0,duration(source))],subs)
                if subs.stat().st_size:
                    subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-i',str(source),'-vf','subtitles=legendas.srt',
                                    '-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(target)],cwd=temporary,check=True)
                else:
                    shutil.copy2(source,target)
        elif a.task == 'cortes' or a.engine == 'basic':
            from editor_n1 import edit
            edit(source,target,subtitle=a.task!='cortes' and not a.sem_legendas)
        elif a.engine=='vision':
            if not a.edit_plan:p.error('Informe o plano de edição.')
            from vision_profissional_n1 import edit
            config=json.loads(Path(a.edit_plan).read_text(encoding='utf-8'))
            profile=json.loads(Path(a.reference_profile).read_text(encoding='utf-8')) if a.reference_profile else None
            edit(source,target,config,profile)
        elif a.engine in ('reference','professional'):
            if not a.reference:p.error('Informe --reference para editar com referência')
            if a.engine=='professional':
                from modelo_profissional_n1 import edit
            else:
                from edicao_referencia_n1 import edit
            profile=json.loads(Path(a.reference_profile).read_text(encoding='utf-8')) if a.reference_profile else None
            edit(source,a.reference,target,instructions=a.instructions,profile=profile)
        elif a.engine == 'remotion':
            from editor_remotion_n1 import edit
            edit(source,target,subtitle=not a.sem_legendas)
        else:
            subprocess.run([sys.executable,str(root/"editor_n1_v14.py"),str(source),str(target),"--instructions",a.instructions],check=True)
        if a.task=='edicao' and a.engine!='vision':
            from instrucoes_n1 import prepare
            from sonorizacao_n1 import apply_audio
            sound_plan=prepare(a.instructions,a.engine,len(a.reference))
            apply_audio(target,sound_plan['instructions'])
        from midia_n1 import probe
        probe(target)
        effective_engine=a.engine if a.task=='edicao' else 'basic' if a.task=='cortes' else 'ffmpeg'
        print(json.dumps({'ok':True,'output':str(target),'engine':effective_engine},ensure_ascii=False))
    return 0

if __name__=="__main__":
    sys.exit(main())
