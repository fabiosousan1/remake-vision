"""Representação pública: relatórios e caminhos completos ficam no computador."""
import hashlib
import re

INTERNAL=re.compile(r'(?:[A-Za-z]:[\\/]|\\\\|Traceback|subprocess|site-packages|returned non-zero|Command\s*\[|\bffmpeg\b|\bpython\.exe\b|/(?:Users|home|tmp|var)/|\{\s*\")',re.I)

def result_id(value):
    return 'result:'+hashlib.sha256(str(value).encode()).hexdigest() if value else ''

def message(value):
    text=str(value or '')
    if INTERNAL.search(text) or len(text)>450:
        return 'Não foi possível concluir esta etapa. Confira o arquivo e tente novamente. O diagnóstico foi registrado no computador.'
    return text

def public_payload(value,key=''):
    if isinstance(value,dict):
        return {k:public_payload(v,k) for k,v in value.items() if k not in {'path','folder','log','progress_log','command','stderr','stdout'}}
    if isinstance(value,list):return [public_payload(v,key) for v in value]
    if key=='output':return result_id(value)
    if key=='error':return message(value)
    if isinstance(value,str) and value in {'ffmpeg','ffprobe','faster-whisper','opencv-python','fonttools','node','onnxruntime'}:return value
    if isinstance(value,str) and INTERNAL.search(value):return message(value)
    return value
