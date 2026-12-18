"""Uploads temporários identificados por tokens; nomes do cliente não viram caminhos."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import uuid
from midia_n1 import probe

MAX_VIDEO_BYTES=250*1024*1024
MAX_BATCH_VIDEOS=30
MAX_REFERENCES=10
TOKEN=re.compile(r'^[0-9a-f]{32}$')


class AssetStore:
    def __init__(self,root):
        self.root=Path(root)

    def paths(self,token):
        if not isinstance(token,str) or not TOKEN.fullmatch(token):raise ValueError('Identificador de upload inválido.')
        return self.root/(token+'.mp4'),self.root/(token+'.json')

    def receive(self,stream,length,role,name):
        if role not in ('video','reference'):raise ValueError('Tipo de upload inválido.')
        if not 0<length<=MAX_VIDEO_BYTES:raise ValueError('Cada MP4 deve ter até 250 MB.')
        self.root.mkdir(parents=True,exist_ok=True)
        if shutil.disk_usage(self.root).free<length+256*1024*1024:raise ValueError('Espaço insuficiente para receber o vídeo.')
        token=uuid.uuid4().hex;video,metadata=self.paths(token);digest=hashlib.sha256()
        try:
            remaining=length
            with video.open('xb') as output:
                while remaining:
                    chunk=stream.read(min(1024*1024,remaining))
                    if not chunk:raise ValueError('Upload incompleto.')
                    output.write(chunk);digest.update(chunk);remaining-=len(chunk)
            data=probe(video)
            name=''.join(c for c in str(name) if ord(c)>=32)[:180] or ('referencia.mp4' if role=='reference' else 'video.mp4')
            info={'id':token,'role':role,'name':name,'size':length,'sha256':digest.hexdigest(),'duration':float(data['format']['duration'])}
            metadata.write_text(json.dumps(info,ensure_ascii=False),encoding='utf-8')
            return info
        except Exception:
            video.unlink(missing_ok=True);metadata.unlink(missing_ok=True);raise

    def get(self,token,role):
        video,metadata=self.paths(token)
        try:info=json.loads(metadata.read_text(encoding='utf-8'))
        except (OSError,ValueError) as exc:raise ValueError('Upload não encontrado. Selecione os arquivos e tente novamente.') from exc
        if info.get('id')!=token or info.get('role')!=role or not video.is_file():raise ValueError('Tipo de arquivo não corresponde ao pedido.')
        return {**info,'path':video}

    def remove(self,token):
        video,metadata=self.paths(token)
        video.unlink(missing_ok=True);metadata.unlink(missing_ok=True)


def validate_batch(payload,store):
    if not isinstance(payload,dict):raise ValueError('Pedido de edição inválido.')
    videos=payload.get('videos',[]);references=payload.get('references',[])
    if not isinstance(videos,list) or not 1<=len(videos)<=MAX_BATCH_VIDEOS:raise ValueError('Selecione de 1 a 30 vídeos por lote.')
    if not isinstance(references,list) or len(references)>MAX_REFERENCES:raise ValueError('Selecione no máximo 10 referências.')
    if any(not isinstance(token,str) for token in videos+references):raise ValueError('Uploads inválidos.')
    if len(set(videos))!=len(videos) or len(set(references))!=len(references):raise ValueError('O lote contém uploads duplicados.')
    engine=payload.get('engine','reference')
    if engine not in ('reference','professional','basic','custom','remotion','vision'):raise ValueError('Modo de edição inválido.')
    instructions=payload.get('instructions','')
    from instrucoes_n1 import prepare
    if engine=='vision':
        from vision_profissional_n1 import settings,validate_captions
        motion=settings(payload.get('motion') or {})
        assets=[store.get(token,'video') for token in videos]
        if payload.get('motion',{}).get('captions') is not None:
            if len(videos)!=1:raise ValueError('Legendas corrigidas são aplicadas a um vídeo por vez.')
            motion['captions']=validate_captions(payload['motion']['captions'],assets[0]['duration'])
        return {'engine':'vision','instructions':'','motion':motion,'instruction_plan':{'engine':'vision','applied':['Preset '+motion['preset'],'Motion e som guiados pela sua fala'],'warnings':['Não reconstrói automaticamente todos os efeitos da referência.']},'videos':assets,'references':[store.get(token,'reference') for token in references]}
    plan=prepare(instructions,engine,len(references),audio=payload.get('audio'),visual=payload.get('visual'));engine=plan['engine'];instructions=plan['instructions']
    if engine in ('reference','professional') and not references:raise ValueError('Selecione uma referência para este modo.')
    if engine not in ('reference','professional') and references:raise ValueError('Use o modo Editar com referência ou Profissional em camadas para aplicar os vídeos de referência.')
    from instrucoes_n1 import validate
    if 'camadas' in validate(instructions):
        from modelos_referencia_n1 import describe_plan
        from recorte_n1 import available
        if not available()['available']:raise ValueError('Recorte indisponível: ONNX Runtime, OpenCV e NumPy são necessários.')
        plan=describe_plan(plan,store.get(references[0],'reference')['sha256'])
    return {'engine':engine,'instructions':instructions,'instruction_plan':plan,
            'videos':[store.get(token,'video') for token in videos],
            'references':[store.get(token,'reference') for token in references]}
