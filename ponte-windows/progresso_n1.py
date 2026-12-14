"""Lê somente o final do log do trabalho atual, sem expor caminhos ao navegador."""
from pathlib import Path
import json,math

LABELS={'baixando_modelo':'Preparando o modelo de recorte','transcrevendo':'Transcrevendo sua fala',
        'recorte':'Recortando o apresentador','compondo':'Compondo cenas e legendas','sonorizando':'Mixando voz, música e efeitos','concluido':'Finalizando o MP4'}

def read_progress(state,output_folder):
    if not state.get('running') or not state.get('progress_log'):return None
    try:
        folder=Path(output_folder).resolve();path=Path(state['progress_log']).resolve()
        if path.parent!=folder or path.suffix!='.log':return None
        with path.open('rb') as stream:
            stream.seek(0,2);length=stream.tell();stream.seek(max(0,length-65536));tail=stream.read().decode('utf-8','replace')
        current=None;duration=None
        for line in tail.splitlines():
            if line.startswith('N1_PROGRESS '):
                try:record=json.loads(line[len('N1_PROGRESS '):])
                except ValueError:continue
                if record.get('phase') not in LABELS:continue
                value=record.get('percent')
                if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):continue
                current={'phase':record['phase'],'label':LABELS[record['phase']],'percent':max(0,min(100,value))}
                duration=record.get('duration',duration)
            elif current and current['phase']=='compondo' and line.startswith('out_time_us='):
                try:
                    if duration and float(duration)>0:current['percent']=min(99,max(0,float(line.split('=',1)[1])/1000000/float(duration)*100))
                except (ValueError,TypeError):pass
        return current
    except (OSError,ValueError,TypeError):return None
