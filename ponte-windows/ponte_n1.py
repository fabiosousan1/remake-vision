import re
"""ESTILO CLOUD N1: ponte local para baixar Pins autorizados."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import json, subprocess, threading, webbrowser, shutil, re, os, sys, time, copy, secrets, hmac
import importlib.util
from publico_n1 import public_payload, result_id
from instrucoes_n1 import validate, PRESETS

HOST="127.0.0.1"
PORT=int(os.environ.get('N1_PORT','8765'))
ORIGIN="https://fabiosousan1.github.io"
OFFICIAL_PATH="/remake-vision/"
PAIRING_HEADER="X-Vision-Pairing"
MEDIA_TOKEN_TTL=600
_media_tokens={}
_media_lock=threading.Lock()
DATA_DIR=Path(os.environ['N1_DATA_DIR']).resolve() if os.environ.get('N1_DATA_DIR') else Path.home()/"Downloads"
FOLDER=DATA_DIR/"ESTILO_N1_Referencias"
FOLDER.mkdir(parents=True,exist_ok=True)
PAIRING_FILE=Path(os.environ['N1_PAIRING_FILE']).expanduser() if os.environ.get('N1_PAIRING_FILE') else DATA_DIR/".vision-pairing-code"
def _normalize_pairing_code(value):
    return re.sub(r'[^A-Za-z0-9]','',str(value or '')).upper()
def _format_pairing_code(value):
    value=_normalize_pairing_code(value)
    return '-'.join(value[i:i+4] for i in range(0,len(value),4))
def load_pairing_code():
    try:
        existing=_normalize_pairing_code(PAIRING_FILE.read_text(encoding='utf-8'))
        if len(existing)>=12:
            return _format_pairing_code(existing)
    except OSError:
        pass
    alphabet='ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    code=''.join(secrets.choice(alphabet) for _ in range(16))
    PAIRING_FILE.parent.mkdir(parents=True,exist_ok=True)
    temporary=PAIRING_FILE.with_suffix('.tmp')
    temporary.write_text(_format_pairing_code(code)+'\n',encoding='utf-8')
    try:temporary.chmod(0o600)
    except OSError:pass
    os.replace(temporary,PAIRING_FILE)
    try:PAIRING_FILE.chmod(0o600)
    except OSError:pass
    return _format_pairing_code(code)
PAIRING_CODE=load_pairing_code()
def pairing_matches(value):
    return bool(value) and hmac.compare_digest(_normalize_pairing_code(value),_normalize_pairing_code(PAIRING_CODE))
def issue_media_token(digest):
    token=secrets.token_urlsafe(32)
    now=time.time()
    with _media_lock:
        for key,(value,expires) in list(_media_tokens.items()):
            if expires<=now:del _media_tokens[key]
        _media_tokens[token]=(digest,now+MEDIA_TOKEN_TTL)
    return token
def media_token_matches(token,digest):
    with _media_lock:
        value,expires=_media_tokens.get(token,(None,0))
        if expires<=time.time():
            _media_tokens.pop(token,None);return False
    return bool(value) and hmac.compare_digest(value,digest)
from biblioteca_reels_n1 import ReferenceLibrary,stream_video
reference_library=ReferenceLibrary([FOLDER,DATA_DIR/'videos de referencias'])
from tarefas_sociais_n1 import SocialJobs
social_jobs=SocialJobs(FOLDER/'AnalisesSociais')
lock=threading.Lock()
state={"running":False,"done":0,"total":0,"errors":[],"current":"","finished":False}
PIN=re.compile(r"^/pin/(\d+)/?$")
def normalize(url):
    try:
        p=urlparse(url)
        if p.scheme!="https" or p.hostname not in ("pinterest.com","www.pinterest.com","br.pinterest.com"):
            return None
        m=PIN.fullmatch(p.path)
        return "https://www.pinterest.com/pin/"+m.group(1)+"/" if m else None
    except Exception:
        return None
def worker(urls):
    for url in urls:
        with lock: state["current"]=url
        try:
            proc=subprocess.run([sys.executable,"-m","gallery_dl","-d",str(FOLDER),"--download-archive",str(FOLDER/".pinterest-downloads.sqlite3"),"-o","skip=true",url],capture_output=True,encoding='utf-8',errors='replace',timeout=240)
            if proc.returncode!=0:
                with lock: state["errors"].append(url+": "+(proc.stderr or proc.stdout)[-220:])
        except Exception as e:
            with lock: state["errors"].append(url+": "+str(e))
        with lock: state["done"]+=1
    with lock: state["running"]=False;state["finished"]=True;state["current"]=""
class Handler(BaseHTTPRequestHandler):
    def handle(self):
        try:
            super().handle()
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            # Navegar, atualizar ou cancelar um download encerra o socket.
            self.close_connection = True

    def log_message(self,*args): pass
    def headers_cors(self):
        origin=self.headers.get('Origin')
        self.send_header("Access-Control-Allow-Origin",origin if origin in (ORIGIN,self.local_origin()) else ORIGIN)
        self.send_header("Vary","Origin")
        self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type, X-Video-Name, X-Edit-Instructions, X-Vision-Pairing")
        self.send_header("Access-Control-Allow-Private-Network","true")
        self.send_header("Cache-Control","no-store")
    def reply(self,code,obj):
        data=json.dumps(public_payload(obj),ensure_ascii=False).encode()
        self.send_response(code);self.headers_cors()
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers();self.wfile.write(data)
    def allowed(self):
        origin=self.headers.get('Origin')
        if origin==self.local_origin(): return True
        if origin==ORIGIN:
            referer=self.headers.get('Referer')
            if not referer:return True
            parsed=urlparse(referer)
            return parsed.scheme=='https' and parsed.netloc=='fabiosousan1.github.io' and (parsed.path==OFFICIAL_PATH.rstrip('/') or parsed.path.startswith(OFFICIAL_PATH))
        return not origin and self.headers.get('Host')==self.local_origin().split('://')[1] and self.headers.get('Sec-Fetch-Site')=='same-origin'
    def paired(self):
        return pairing_matches(self.headers.get(PAIRING_HEADER))
    def require_pairing(self):
        if self.paired():return True
        self.reply(401,{"error":"Pareamento necessário. Informe o código exibido na janela da ponte.","pairing_required":True,"paired":False})
        return False
    def local_origin(self):
        return 'http://127.0.0.1:'+str(self.server.server_address[1])
    def do_OPTIONS(self):
        if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
        self.send_response(204);self.headers_cors();self.end_headers()
    def do_GET(self):
        if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
        if urlparse(self.path).path=="/status":
            if not self.paired():
                return self.reply(200,{"ok":True,"service":"vision-bridge","version":2,"pairing_required":True,"paired":False})
            with lock: snapshot=dict(state)
            return self.reply(200,{"ok":True,"service":"vision-bridge","version":2,"pairing_required":False,"paired":True,**snapshot})
        return self.reply(404,{"error":"Não encontrado"})
    def do_POST(self):
        if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
        if self.path!="/download":return self.reply(404,{"error":"Não encontrado"})
        if not self.require_pairing():return
        if not self.headers.get("Content-Type","").startswith("application/json"):
            return self.reply(415,{"error":"Use JSON"})
        try:
            length=int(self.headers.get("Content-Length","0"))
            if length<1 or length>20000:return self.reply(413,{"error":"Lista muito grande"})
            payload=json.loads(self.rfile.read(length))
            incoming=payload.get("urls",[])
            if not isinstance(incoming,list) or len(incoming)>30:return self.reply(400,{"error":"Máximo de 30 Pins por lote"})
            urls=list(dict.fromkeys(x for raw in incoming if isinstance(raw,str) if (x:=normalize(raw))))
            if not urls:return self.reply(400,{"error":"Nenhum Pin válido"})
            with lock:
                if state["running"]:return self.reply(409,{"error":"Já existe um lote em andamento"})
                state.update(running=True,done=0,total=len(urls),errors=[],current="",finished=False)
            threading.Thread(target=worker,args=(urls,),daemon=True).start()
            return self.reply(202,{"ok":True,"accepted":len(urls)})
        except Exception as e:return self.reply(400,{"error":str(e)})

# Editor local: upload somente a partir da origem autorizada e do próprio computador.
EDIT_FOLDER=DATA_DIR/"ESTILO_N1_Editados"
EDIT_FOLDER.mkdir(parents=True,exist_ok=True)
edit_state={"running":False,"finished":False,"error":"","output":"","clips":0}
edit_lock=threading.Lock()
EDIT_STATE_FILE=EDIT_FOLDER/'edit-state.json'
from arquivos_edicao_n1 import AssetStore,validate_batch
asset_store=AssetStore(EDIT_FOLDER/'uploads')
active_asset_ids=set()

def save_edit_state():
    temporary=EDIT_STATE_FILE.with_suffix('.tmp')
    temporary.write_text(json.dumps(edit_state,ensure_ascii=False),encoding='utf-8')
    os.replace(temporary,EDIT_STATE_FILE)

def restore_edit_state():
    try:
        saved=json.loads(EDIT_STATE_FILE.read_text(encoding='utf-8'))
        if not isinstance(saved,dict): return
        items=[]
        for item in saved.get('items',[]):
            if not isinstance(item,dict):continue
            path=Path(item.get('output') or EDIT_FOLDER)
            valid=path.is_file() and path.resolve().parent==EDIT_FOLDER.resolve() and path.suffix.lower()=='.mp4'
            items.append({**item,'output':str(path) if valid else '',
                          'status':'completed' if valid else 'error',
                          'error':item.get('error') or ('' if valid else 'Edição interrompida. Envie este vídeo novamente.')})
        if items:
            outputs=[item['output'] for item in items if item['status']=='completed']
            edit_state.update(running=False,finished=True,output=outputs[-1] if outputs else '',error='' if outputs else 'Nenhum vídeo do lote foi concluído.',
                              items=items,total=len(items),completed=len(outputs),job_id=saved.get('job_id',''),
                              reference_profile=saved.get('reference_profile'),reference_count=saved.get('reference_count',0),
                              instruction_plan=saved.get('instruction_plan') if isinstance(saved.get('instruction_plan'),dict) else None,
                              engine=saved.get('engine','reference'),stage=saved.get('stage','concluido'))
            return
        output=Path(saved.get('output') or EDIT_FOLDER)
        if saved.get('running'):
            edit_state.update(running=False,finished=True,error='A ponte foi encerrada durante a edição. Selecione o vídeo para tentar novamente.',output='')
        elif output.is_file() and output.resolve().parent==EDIT_FOLDER.resolve() and output.suffix.lower()=='.mp4':
            edit_state.update(running=False,finished=True,error='',output=str(output),clips=saved.get('clips',0),job_id=saved.get('job_id',''))
    except (OSError,ValueError,TypeError):
        pass

restore_edit_state()

def edit_capabilities():
    root = Path(__file__).resolve().parent
    missing = [name for name in ('ffmpeg', 'ffprobe') if not shutil.which(name)]
    if importlib.util.find_spec('faster_whisper') is None:
        missing.append('faster-whisper')
    custom_missing = missing + [package for module, package in (('cv2', 'opencv-python'), ('fontTools', 'fonttools')) if importlib.util.find_spec(module) is None]
    custom_missing += [name for name in ('motor_hibrido_n1.py', 'editor_n1_v14.py') if not (root / name).is_file()]
    remotion_version=''
    try:
        remotion_version=json.loads((root/'remotion/node_modules/@remotion/renderer/package.json').read_text(encoding='utf-8'))['version']
        expected=json.loads((root/'remotion/package.json').read_text(encoding='utf-8'))['dependencies']['@remotion/renderer']
        remotion_ready=bool(shutil.which('node') and remotion_version==expected and tuple(map(int,remotion_version.split('.'))) >= (4,0,410))
    except (OSError,ValueError,KeyError,TypeError):
        remotion_ready=False
    professional_missing=custom_missing+([] if remotion_ready else ['Remotion (INSTALAR_REMOTION.bat)'])
    for resource in ('node_modules/@remotion/fonts/package.json','node_modules/@remotion/media/package.json','public/fonts/Montserrat.ttf','templates/comparacao-profissional.json'):
        if not (root/'remotion'/resource).is_file():professional_missing.append(resource)
    from modelos_referencia_n1 import public_models
    from recorte_n1 import available as cutout_available
    from estilos_visuais_n1 import catalog as visual_catalog
    vision_missing=professional_missing+[name for name in ('public/fonts/Anton.ttf','src/VisionPro.jsx') if not (root/'remotion'/name).is_file()]
    return {'vision':not vision_missing,'vision_presets':['autoridade','impacto','tutorial'],'transcript_editor':True,'export_artifacts':True,'visual_styles':visual_catalog(),'advanced_layers':cutout_available(),'short_preview':True,'scene_models':public_models(not custom_missing,not professional_missing),'api_version':2,'instruction_plan':True,'audio_mixing':True,'max_instructions':100000,'delete_result':True,'basic': not missing, 'remotion': not missing and remotion_ready,
            'custom': not custom_missing, 'reference':not custom_missing,'professional':not professional_missing,'batch':True,'max_batch_videos':30,'max_references':10,
            'presets': list(PRESETS),'remotion_version':remotion_version,
            'missing': {'vision':vision_missing,'basic': missing, 'custom': custom_missing,
                        'reference':custom_missing,'professional':professional_missing,'remotion': missing + ([] if remotion_ready else ['Remotion (INSTALAR_REMOTION.bat)'])}}

def render_edit(source,target,engine,instructions,references=(),profile=None,motion=None):
    log=target.with_suffix('.log');root=Path(__file__).resolve().parent
    command=[sys.executable,str(root/'motor_hibrido_n1.py'),'edicao','--engine',engine,'--video',str(source),'--saida',str(target),'--instructions',instructions]
    if engine=='vision':
        request=target.with_suffix('.request.json');request.write_text(json.dumps(motion or {},ensure_ascii=False),encoding='utf-8');command.extend(['--edit-plan',str(request)])
    for reference in references:command.extend(['--reference',str(reference)])
    if profile:command.extend(['--reference-profile',str(profile)])
    with edit_lock:edit_state['progress_log']=str(log)
    try:
        with log.open('w',encoding='utf-8') as output_log:
            subprocess.run(command,stdout=output_log,stderr=subprocess.STDOUT,check=True,timeout=7200,
                           env={**os.environ,'PYTHONUTF8':'1','PYTHONIOENCODING':'utf-8'})
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True,timeout=7200)
        if not target.is_file() or not target.stat().st_size:raise RuntimeError('MP4 ausente')
    except subprocess.CalledProcessError as exc:
        lines=log.read_text(encoding='utf-8',errors='replace').splitlines() if log.is_file() else []
        detail=next((line for line in reversed(lines) if line.strip()),str(exc))[-600:]
        raise RuntimeError(detail) from exc
    return log

def batch_worker(batch):
    assets=batch['videos']+batch['references'];profile_path=None
    try:
        if batch['references']:
            from modelos_referencia_n1 import analyze_batch
            profile=analyze_batch([asset['path'] for asset in batch['references']],batch['engine'])
            from modelos_referencia_n1 import annotate_profile
            profile=annotate_profile(profile,batch['engine'])
            for measured,asset in zip(profile['referencias'],batch['references']):measured['arquivo']=asset['name']
            profile_path=EDIT_FOLDER/('perfil_'+str(time.time_ns())+'.json')
            profile_path.write_text(json.dumps(profile,ensure_ascii=False,indent=2),encoding='utf-8')
            with edit_lock:
                if profile.get('scene_model') and edit_state.get('instruction_plan'):
                    from modelos_referencia_n1 import describe_plan
                    edit_state['instruction_plan']=describe_plan(edit_state['instruction_plan'],profile['referencias'][0]['sha256'])
                edit_state.update(reference_profile=profile,stage='editando');save_edit_state()
        for index,asset in enumerate(batch['videos']):
            target=EDIT_FOLDER/('editado_'+str(time.time_ns())+'.mp4')
            with edit_lock:
                edit_state['items'][index]['status']='running';edit_state['current']=index+1;save_edit_state()
            try:
                args=(asset['path'],target,batch['engine'],batch['instructions'],[r['path'] for r in batch['references']],profile_path)
                log=render_edit(*args,motion=batch['motion']) if batch['engine']=='vision' else render_edit(*args)
                from modelos_referencia_n1 import scene_details
                details=scene_details(target)
                with edit_lock:
                    edit_state['items'][index].update(status='completed',output=str(target),log=str(log),error='',scene_plan=details)
                    edit_state['completed']+=1;edit_state['output']=str(target);save_edit_state()
            except Exception as exc:
                with edit_lock:
                    edit_state['items'][index].update(status='error',error=str(exc),log=str(target.with_suffix('.log')));save_edit_state()
        with edit_lock:
            edit_state.update(running=False,finished=True,stage='concluido',error='' if edit_state['completed'] else 'Nenhum vídeo foi concluído. Confira os erros do lote.')
            save_edit_state()
    except Exception as exc:
        with edit_lock:
            for item in edit_state.get('items',[]):
                if item['status'] in ('queued','running'):item.update(status='error',error=str(exc))
            edit_state.update(running=False,finished=True,error=str(exc),stage='erro');save_edit_state()
    finally:
        with edit_lock:
            for asset in assets:
                active_asset_ids.discard(asset['id'])
                try:asset_store.remove(asset['id'])
                except OSError:pass
def edit_worker(source, engine="basic", instructions=""):
    target=EDIT_FOLDER/("editado_"+str(time.time_ns())+".mp4")
    log=target.with_suffix('.log')
    try:
        render_edit(source,target,engine,instructions)
        with edit_lock:
            edit_state.update(running=False,finished=True,error='',output=str(target),clips=0,log=str(log))
            save_edit_state()
    except Exception as exc:
        detail=str(exc)
        if isinstance(exc,subprocess.CalledProcessError) and log.is_file():
            lines=log.read_text(encoding='utf-8',errors='replace').splitlines()
            detail=next((line for line in reversed(lines) if line.strip()),detail)[-600:]
        with edit_lock:
            edit_state.update(running=False,finished=True,error=detail,output='',log=str(log))
            save_edit_state()
    finally:
        try: source.unlink(missing_ok=True)
        except OSError: pass

class EditorHandler(Handler):
    def do_GET(self):
        from vision_api_n1 import handle
        if handle(self,'GET',asset_store,edit_state,edit_lock,EDIT_FOLDER):return
        static={'/vision-pro.js':'vision-pro.js','/vision-pro.css':'vision-pro.css','/ponte-windows/remotion/public/fonts/Anton.ttf':'ponte-windows/remotion/public/fonts/Anton.ttf','/ponte-windows/remotion/public/fonts/Montserrat.ttf':'ponte-windows/remotion/public/fonts/Montserrat.ttf','/': 'index.html','/index.html':'index.html','/editor-n1.js':'editor-n1.js','/referencias-n1.js':'referencias-n1.js','/studio.html':'studio.html','/plataformas-n1.js':'plataformas-n1.js','/biblioteca-links-n1.js':'biblioteca-links-n1.js','/captacao-n1.js':'captacao-n1.js','/referencias-pesquisadas-n1.json':'referencias-pesquisadas-n1.json','/COMANDO_REFERENCIAS_N1.txt':'COMANDO_REFERENCIAS_N1.txt','/privacy.html':'privacy.html','/terms.html':'terms.html'}
        pathname=urlparse(self.path).path
        if pathname in static:
            path=Path(__file__).resolve().parent.parent/static[pathname]
            if not path.is_file(): return self.reply(404,{'error':'Interface ausente'})
            content=path.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type',{'.css':'text/css; charset=utf-8','.ttf':'font/ttf','.js':'application/javascript; charset=utf-8','.json':'application/json; charset=utf-8','.txt':'text/plain; charset=utf-8'}.get(path.suffix,'text/html; charset=utf-8'))
            self.send_header('Content-Length',str(len(content)));self.send_header('Cache-Control','no-store')
            self.end_headers();self.wfile.write(content);return
        if pathname=='/favicon.ico':
            self.send_response(204);self.end_headers();return
        if pathname=='/reference-library':
            if not self.allowed():return self.reply(403,{'error':'Origem não autorizada'})
            if not self.require_pairing():return
            videos=[]
            for row in reference_library.public():
                row=dict(row);row['url']=row['url']+'?media_token='+issue_media_token(row['id']);videos.append(row)
            return self.reply(200,{'videos':videos,'duplicates':reference_library.duplicates()})
        if pathname=='/reference-jobs':
            if not self.allowed():return self.reply(403,{'error':'Origem não autorizada'})
            if not self.require_pairing():return
            return self.reply(200,social_jobs.snapshot())
        if pathname.startswith('/reference-library/'):
            if not self.allowed():return self.reply(403,{'error':'Origem não autorizada'})
            token=pathname.removeprefix('/reference-library/').removesuffix('.mp4')
            from urllib.parse import parse_qs
            media_token=parse_qs(urlparse(self.path).query).get('media_token',[''])[0]
            if not self.paired() and not media_token_matches(media_token,token):
                return self.reply(401,{'error':'Pareamento necessário para acessar a biblioteca.','pairing_required':True,'paired':False})
            path=reference_library.find(token)
            if not path:return self.reply(404,{'error':'Referência não encontrada'})
            return stream_video(self,path)
        if self.path=="/edit-capabilities":
            if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
            if not self.require_pairing():return
            return self.reply(200,edit_capabilities())
        if self.path=="/edit-status":
            if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
            if not self.require_pairing():return
            with edit_lock: snapshot=copy.deepcopy(edit_state)
            from progresso_n1 import read_progress
            snapshot["progress"]=read_progress(snapshot,EDIT_FOLDER)
            return self.reply(200,{"ok":True,**snapshot})
        if pathname=="/edit-result":
            if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
            if not self.require_pairing():return
            from urllib.parse import parse_qs
            query=parse_qs(urlparse(self.path).query)
            with edit_lock:
                if 'item' in query:
                    try:
                        index=int(query['item'][0]);items=edit_state.get('items',[])
                        if not 0<=index<len(items) or items[index]['status']!='completed':raise ValueError()
                        path=Path(items[index]['output'])
                    except (ValueError,IndexError,KeyError):return self.reply(404,{'error':'Vídeo do lote indisponível'})
                else:path=Path(edit_state["output"]) if edit_state["output"] else None
            if not path or not path.is_file():return self.reply(404,{"error":"Vídeo ainda não disponível"})
            self.send_response(200);self.headers_cors()
            self.send_header("Content-Type","video/mp4")
            self.send_header("Content-Disposition",'attachment; filename="ESTILO_N1_editado.mp4"')
            self.send_header("Content-Length",str(path.stat().st_size))
            self.end_headers()
            with path.open("rb") as video:
                shutil.copyfileobj(video,self.wfile)
            return
        return super().do_GET()
    def do_POST(self):
        from vision_api_n1 import handle
        if handle(self,'POST',asset_store,edit_state,edit_lock,EDIT_FOLDER):return
        if not self.allowed():return self.reply(403,{'error':'Origem não autorizada'})
        if not self.require_pairing():return
        pathname=urlparse(self.path).path
        if pathname=='/edit-delete':
            if not self.allowed():return self.reply(403,{'error':'Origem não autorizada'})
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(415,{'error':'Use JSON'})
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=4096:return self.reply(413,{'error':'Pedido inválido'})
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict):raise ValueError('Pedido inválido')
                with edit_lock:
                    if edit_state.get('running'):return self.reply(409,{'error':'Edição em andamento'})
                    if not payload.get('job_id') or payload['job_id']!=edit_state.get('job_id'):return self.reply(409,{'error':'Resultado mudou. Atualize a página antes de excluir.'})
                    items=edit_state.get('items',[])
                    index=payload.get('item')
                    if items:
                        if type(index) is not int or not 0<=index<len(items) or items[index].get('status')!='completed':return self.reply(404,{'error':'Resultado indisponível'})
                        value=items[index].get('output')
                    else:
                        if index is not None:raise ValueError('Item inválido')
                        value=edit_state.get('output')
                    if not value: return self.reply(404,{'error':'Resultado indisponível'})
                    path=Path(value)
                    if path.is_symlink() or path.resolve().parent!=EDIT_FOLDER.resolve() or not re.fullmatch(r'editado_[0-9]+\.mp4',path.name):raise ValueError('Somente arquivos gerados pela edição podem ser excluídos.')
                    if payload.get('output') not in (str(path),result_id(path)):return self.reply(409,{'error':'Arquivo mudou. Atualize a página.'})
                    path.unlink(missing_ok=True)
                    if items:
                        items.pop(index)
                        remaining=[x['output'] for x in items if x.get('status')=='completed' and x.get('output')]
                        edit_state.update(items=items,total=len(items),completed=len(remaining),output=remaining[-1] if remaining else '',finished=bool(remaining),error='')
                    else:
                        edit_state.update(output='',finished=False,error='')
                    if not edit_state.get('output'):
                        edit_state.update(items=[],total=0,completed=0,reference_profile=None,reference_count=0,instruction_plan=None,stage='excluido',log='')
                    save_edit_state()
                return self.reply(200,{'ok':True,'deleted':True})
            except (ValueError,TypeError,OSError) as error:return self.reply(422,{'error':str(error)})
        if pathname=='/edit-plan':
            if not self.allowed():return self.reply(403,{'error':'Origem não autorizada'})
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(415,{'error':'Use JSON'})
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=1500000:return self.reply(413,{'error':'Pedido de plano muito grande'})
                payload=json.loads(self.rfile.read(length))
                if not isinstance(payload,dict):raise ValueError('Plano inválido.')
                if payload.get('engine')=='vision':
                    from vision_profissional_n1 import settings
                    config=settings(payload.get('motion') or {})
                    return self.reply(200,{'engine':'vision','instructions':'','applied':['Preset '+config['preset'],'Palavras, movimentos e sons sincronizados'],'warnings':['Revise a transcrição. O preset não é uma cópia exata da referência.']})
                from instrucoes_n1 import prepare
                from modelos_referencia_n1 import describe_plan
                plan=prepare(payload.get('instructions',''),payload.get('engine','reference'),payload.get('reference_count',0),audio=payload.get('audio'),visual=payload.get('visual'))
                return self.reply(200,describe_plan(plan,payload.get('reference_sha256')))
            except ImportError:return self.reply(503,{'error':'Dependências do modo de referência não estão instaladas na ponte.'})
            except (ValueError,TypeError) as error:return self.reply(422,{'error':str(error)})
        if pathname=='/reference-jobs':
            if not self.allowed():return self.reply(403,{'error':'Origem não autorizada'})
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(415,{'error':'Use JSON'})
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=64000:return self.reply(413,{'error':'Envie até 30 links por lote'})
                job_id=social_jobs.start(json.loads(self.rfile.read(length)))
                return self.reply(202,{'ok':True,'job_id':job_id})
            except RuntimeError as error:return self.reply(409,{'error':str(error)})
            except (ValueError,TypeError) as error:return self.reply(400,{'error':str(error)})
        if pathname in ('/edit-assets','/edit-batch','/edit-assets/discard'):
            if not self.allowed():return self.reply(403,{'error':'Origem não autorizada'})
            try:
                length=int(self.headers.get('Content-Length','0'))
                self.connection.settimeout(60)
                if pathname=='/edit-assets':
                    if self.headers.get('Content-Type','').split(';')[0]!='video/mp4':return self.reply(415,{'error':'Envie um vídeo MP4'})
                    if not 0<length<=250*1024*1024:return self.reply(413,{'error':'Cada MP4 deve ter até 250 MB'})
                    from urllib.parse import parse_qs,unquote
                    role=parse_qs(urlparse(self.path).query).get('role',['video'])[0]
                    asset=asset_store.receive(self.rfile,length,role,unquote(self.headers.get('X-Video-Name','')))
                    return self.reply(201,asset)
                if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(415,{'error':'Use JSON'})
                if not 0<length<=1500000:return self.reply(413,{'error':'Pedido de lote muito grande'})
                payload=json.loads(self.rfile.read(length))
                if pathname=='/edit-assets/discard':
                    ids=payload.get('ids',[]) if isinstance(payload,dict) else []
                    if not isinstance(ids,list) or len(ids)>40:raise ValueError('Lista de uploads inválida')
                    with edit_lock:
                        for token in ids:
                            if token not in active_asset_ids:asset_store.remove(token)
                    return self.reply(200,{'ok':True})
                batch=validate_batch(payload,asset_store)
                capabilities=edit_capabilities()
                if not capabilities.get(batch['engine']):return self.reply(503,{'error':'Modo indisponível. Atualize as dependências da ponte.'})
                with edit_lock:
                    if edit_state['running']:return self.reply(409,{'error':'Já existe uma edição em andamento'})
                    if any(asset['id'] in active_asset_ids for asset in batch['videos']+batch['references']):return self.reply(409,{'error':'Uploads ainda estão em uso. Aguarde a conclusão.'})
                    batch=validate_batch(payload,asset_store)
                    active_asset_ids.update(asset['id'] for asset in batch['videos']+batch['references'])
                    edit_state.update(running=True,finished=False,error='',output='',job_id=str(time.time_ns()),engine=batch['engine'],
                                      instruction_plan=batch['instruction_plan'],progress_log='',
                                      total=len(batch['videos']),completed=0,reference_count=len(batch['references']),reference_profile=None,
                                      stage='analisando_referencias' if batch['references'] else 'editando',current=0,
                                      items=[{'name':asset['name'],'status':'queued','output':'','error':''} for asset in batch['videos']])
                    save_edit_state()
                threading.Thread(target=batch_worker,args=(batch,),daemon=True).start()
                return self.reply(202,{'ok':True,'message':'Lote iniciado','total':len(batch['videos'])})
            except (ValueError,TypeError,OSError) as exc:return self.reply(422,{'error':str(exc)})
        if self.path=="/drive-save":
            from urllib.parse import unquote
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<1 or length>250*1024*1024:return self.reply(413,{"error":"Envie um MP4 de até 250 MB"})
                if self.headers.get("Content-Type","").split(";")[0] not in ("video/mp4","application/octet-stream"):
                    return self.reply(415,{"error":"Envie um vídeo MP4"})
                name=unquote(self.headers.get("X-Video-Name","")).strip()
                if (not name or name in (".","..") or not name.lower().endswith(".mp4") or len(name)>180
                    or any(c in name for c in '/\\:*?"<>|') or any(ord(c)<32 for c in name) or name.endswith((" ","."))):
                    return self.reply(400,{"error":"Nome de MP4 inválido"})
                folder=FOLDER/"Google Drive"
                folder.mkdir(exist_ok=True)
                target=folder/name
                import tempfile
                temp=None
                try:
                    with tempfile.NamedTemporaryFile(dir=folder,delete=False,suffix=".mp4") as out:
                        temp=Path(out.name);remaining=length
                        while remaining:
                            chunk=self.rfile.read(min(1024*1024,remaining))
                            if not chunk:raise ValueError("Upload incompleto")
                            out.write(chunk);remaining-=len(chunk)
                    with temp.open("rb") as source:
                        header=source.read(12)
                    if len(header)<12 or header[4:8]!=b"ftyp":
                        raise ValueError("O arquivo não é um MP4 válido.")
                    from midia_n1 import probe
                    probe(temp)
                    with lock:
                        if target.exists():
                            return self.reply(200,{"ok":True,"skipped":True,"name":target.name})
                        # link+unlink evita sobrescrever se outro processo criar o destino.
                        try:os.link(temp,target)
                        except FileExistsError:
                            return self.reply(200,{"ok":True,"skipped":True,"name":target.name})
                    return self.reply(200,{"ok":True,"skipped":False,"name":target.name})
                finally:
                    if temp is not None:temp.unlink(missing_ok=True)
            except (ValueError,TypeError,OSError) as exc:return self.reply(400,{"error":str(exc)})
        instructions=""
        if self.path=="/edit?engine=custom":
            if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
            from urllib.parse import unquote
            instructions=unquote(self.headers.get("X-Edit-Instructions",""))
            try: validate(instructions)
            except ValueError as exc: return self.reply(422,{"error":str(exc)})
        if self.path not in ("/edit","/edit?engine=remotion","/edit?engine=custom"):return super().do_POST()
        engine={"/edit?engine=remotion":"remotion","/edit?engine=custom":"custom"}.get(self.path,"basic")
        if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
        capabilities = edit_capabilities()
        if not capabilities[engine]:
            return self.reply(503,{"error":"Modo indisponível. Instale: "+', '.join(capabilities['missing'][engine])})
        if self.headers.get("Content-Type","").split(";")[0]!="video/mp4":
            return self.reply(415,{"error":"Envie um vídeo MP4"})
        try: length=int(self.headers.get("Content-Length","0"))
        except ValueError:return self.reply(400,{"error":"Tamanho inválido"})
        if length<1 or length>250*1024*1024:return self.reply(413,{"error":"Máximo de 250 MB"})
        with edit_lock:
            if edit_state["running"]:return self.reply(409,{"error":"Já existe uma edição em andamento"})
            edit_state.update(running=True,finished=False,error="",output="",clips=0,engine=engine,job_id=str(time.time_ns()),log='',items=[],reference_profile=None)
            save_edit_state()
        source=EDIT_FOLDER/("entrada_"+str(time.time_ns())+".mp4")
        try:
            self.connection.settimeout(60)
            remaining=length
            with source.open("wb") as out:
                while remaining:
                    chunk=self.rfile.read(min(1024*1024,remaining))
                    if not chunk:raise ValueError("Upload incompleto")
                    out.write(chunk);remaining-=len(chunk)
            threading.Thread(target=edit_worker,args=(source,engine,instructions),daemon=True).start()
            return self.reply(202,{"ok":True,"message":"Edição iniciada"})
        except Exception as exc:
            source.unlink(missing_ok=True)
            with edit_lock: edit_state.update(running=False,finished=True,error=str(exc))
            return self.reply(400,{"error":str(exc)})

if __name__=="__main__":
    class LocalServer(ThreadingHTTPServer):
        allow_reuse_address=False
        def server_bind(self):
            if os.name=='nt':
                import socket
                self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            super().server_bind()
    try:
        server=LocalServer((HOST,PORT),EditorHandler)
    except OSError as exc:
        raise SystemExit('Não foi possível abrir a porta '+str(PORT)+'. Pode existir uma ponte antiga em execução. Feche a ponte antiga ou defina N1_PORT para outra porta. Detalhe: '+str(exc))
    print("ESTILO CLOUD N1 | Ponte local")
    print("Pasta:",FOLDER)
    print('Interface local: http://'+HOST+':'+str(PORT)+'/',flush=True)
    print("Site publicado: https://fabiosousan1.github.io/remake-vision/")
    print("Código de pareamento:",PAIRING_CODE)
    print("Informe esse código em Conexões no site. Não compartilhe o código.")
    print("Mantenha esta janela aberta durante o uso.")
    server.serve_forever()
