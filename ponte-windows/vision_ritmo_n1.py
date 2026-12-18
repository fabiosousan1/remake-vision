"""Medição leve de ritmo para presets; não promete reconstruir cortes."""
from pathlib import Path
import hashlib,json,os,subprocess,uuid
import numpy as np
from midia_n1 import probe

def analyze(paths):
    profiles=[]
    cache=Path(os.environ.get('N1_REFERENCE_CACHE',str(Path(__file__).parent/'cache/reference-rhythm')))
    cache.mkdir(parents=True,exist_ok=True)
    for path in map(Path,paths):
        with path.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        record=cache/(digest+'.json')
        try:
            p=json.loads(record.read_text('utf-8'))
            if p.get('version')!=1 or p.get('sha256')!=digest:raise ValueError()
        except (OSError,ValueError):
            duration=float(probe(path)['format']['duration']);rate=min(2,240/duration)
            result=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-an','-vf',f'fps={rate},scale=96:96','-pix_fmt','rgb24','-f','rawvideo','-'],capture_output=True,timeout=180,check=True)
            frames=np.frombuffer(result.stdout,np.uint8)
            if frames.size<96*96*3:raise ValueError('Não foi possível medir a referência.')
            frames=frames.reshape(-1,96*96*3).astype(np.float32)
            changes=np.abs(np.diff(frames,axis=0)).mean(axis=1)
            cuts=[round((i+1)/rate,3) for i,v in enumerate(changes) if v>22]
            gaps=np.diff([0,*cuts,duration]);gaps=gaps[gaps>=.8]
            rhythm=float(np.clip(np.median(gaps) if len(gaps) else 4.5,1.5,6.5))
            p={'version':1,'sha256':digest,'duracao':duration,'amostras':len(frames),'intervalo_amostragem':1/rate,'ritmo':rhythm,'mudancas_candidatas':len(cuts),'cortes_candidatos':cuts,'metodo':'Diferença visual em amostras reduzidas; não equivale a uma lista de cortes executados.'}
            temporary=record.with_name(record.name+'.'+uuid.uuid4().hex+'.tmp')
            temporary.write_text(json.dumps(p,ensure_ascii=False),'utf-8');os.replace(temporary,record)
        profiles.append({**p,'arquivo':path.name})
    return {'ritmo':float(np.median([p['ritmo'] for p in profiles])),'referencias':profiles,'fundo':'0B100E','destaque':'D7FF62','layout':'inteiro',
            'metodo':'Medição de ritmo por conteúdo; cores e fontes pertencem à marca do usuário.', 'limites':['Amostragem não reconstrói motion, identidade, cenas ou falas da referência.']}
