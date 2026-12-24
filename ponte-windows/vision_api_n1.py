"""Endpoints do editor profissional, restritos à origem autorizada e ao pareamento local."""
import copy,json,threading
from pathlib import Path
from urllib.parse import urlparse,parse_qs

jobs={};lock=threading.Lock()
def _body(handler,limit=1500000):
    if handler.headers.get('Content-Type','').split(';')[0]!='application/json':raise ValueError('Use JSON.')
    n=int(handler.headers.get('Content-Length','0'))
    if not 0<n<=limit:raise ValueError('Pedido inválido.')
    value=json.loads(handler.rfile.read(n))
    if not isinstance(value,dict):raise ValueError('Pedido inválido.')
    return value

def handle(handler,method,store,state,state_lock,folder):
    parsed=urlparse(handler.path);query=parse_qs(parsed.query);route=parsed.path
    if route not in ('/edit-transcript','/edit-artifact'):return False
    if not handler.allowed():handler.reply(403,{'error':'Origem não autorizada'});return True
    if not handler.require_pairing():return True
    try:
        if route=='/edit-transcript':
            if method=='POST':
                body=_body(handler);asset=store.get(body.get('id'),'video');token=asset['id']
                with lock:
                    if token not in jobs:
                        if any(j['status']=='running' for j in jobs.values()):raise ValueError('Aguarde a transcrição em andamento.')
                        if len(jobs)>40:jobs.clear()
                        jobs[token]={'status':'running','captions':[],'duration':asset['duration']}
                        def worker():
                            try:
                                from vision_profissional_n1 import transcribe
                                caps=transcribe(asset['path'])
                                with lock:jobs[token].update(status='completed',captions=caps)
                            except Exception:
                                with lock:jobs[token].update(status='error',error='Não foi possível transcrever. Confira se o vídeo tem fala em português e tente novamente.')
                        threading.Thread(target=worker,daemon=True).start()
                    result=copy.deepcopy(jobs[token])
                handler.reply(202,{'id':token,**result})
            else:
                token=query.get('id',[''])[0]
                # Validar token e papel antes de devolver transcrição privada.
                store.get(token,'video')
                with lock:result=copy.deepcopy(jobs.get(token,{'status':'missing','captions':[]}))
                handler.reply(200,result)
            return True
        if method!='GET':handler.reply(405,{'error':'Método inválido'});return True
        kind=query.get('kind',[''])[0]
        if kind not in ('srt','cover'):raise ValueError('Escolha capa ou legenda SRT.')
        with state_lock:
            if state.get('running'):raise ValueError('Aguarde a edição terminar.')
            items=state.get('items',[])
            if items:
                index=int(query.get('item',['0'])[0])
                if not 0<=index<len(items) or items[index].get('status')!='completed':raise ValueError('Resultado indisponível.')
                value=items[index].get('output')
            else:value=state.get('output')
            path=Path(value or folder).resolve().with_suffix('.srt' if kind=='srt' else '.jpg')
            if path.parent!=folder.resolve() or not path.is_file():raise ValueError('Este resultado não tem este formato. Gere uma edição com preset VISION.')
            payload=path.read_bytes()
        handler.send_response(200);handler.headers_cors();handler.send_header('Content-Type','application/x-subrip; charset=utf-8' if kind=='srt' else 'image/jpeg')
        handler.send_header('Content-Disposition','attachment; filename="VISION_'+('legendas.srt' if kind=='srt' else 'capa.jpg')+'"')
        handler.send_header('Content-Length',str(len(payload)));handler.end_headers();handler.wfile.write(payload)
    except (ValueError,TypeError,OSError) as exc:handler.reply(422,{'error':str(exc)})
    return True
