"""ESTILO CLOUD N1: ponte local para baixar Pins autorizados."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import json, subprocess, threading, webbrowser, shutil, re, os, sys, time
import importlib.util
from instrucoes_n1 import validate, PRESETS

HOST="127.0.0.1"
PORT=int(os.environ.get('N1_PORT','8765'))
ORIGIN="https://fabiosousan1.github.io"
DATA_DIR=Path(os.environ['N1_DATA_DIR']).resolve() if os.environ.get('N1_DATA_DIR') else Path.home()/"Downloads"
FOLDER=DATA_DIR/"ESTILO_N1_Referencias"
FOLDER.mkdir(parents=True,exist_ok=True)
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
    def log_message(self,*args): pass
    def headers_cors(self):
        origin=self.headers.get('Origin')
        self.send_header("Access-Control-Allow-Origin",origin if origin in (ORIGIN,self.local_origin()) else ORIGIN)
        self.send_header("Vary","Origin")
        self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type, X-Video-Name, X-Edit-Instructions")
        self.send_header("Access-Control-Allow-Private-Network","true")
        self.send_header("Cache-Control","no-store")
    def reply(self,code,obj):
        data=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code);self.headers_cors()
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers();self.wfile.write(data)
    def allowed(self):
        origin=self.headers.get('Origin')
        if origin in (ORIGIN,self.local_origin()): return True
        return not origin and self.headers.get('Host')==self.local_origin().split('://')[1] and self.headers.get('Sec-Fetch-Site')=='same-origin'
    def local_origin(self):
        return 'http://127.0.0.1:'+str(self.server.server_address[1])
    def do_OPTIONS(self):
        if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
        self.send_response(204);self.headers_cors();self.end_headers()
    def do_GET(self):
        if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
        if self.path=="/status":
            with lock: snapshot=dict(state)
            return self.reply(200,{"ok":True,"folder":str(FOLDER),**snapshot})
        return self.reply(404,{"error":"Não encontrado"})
    def do_POST(self):
        if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
        if self.path!="/download":return self.reply(404,{"error":"Não encontrado"})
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
            return self.reply(202,{"ok":True,"accepted":len(urls),"folder":str(FOLDER)})
        except Exception as e:return self.reply(400,{"error":str(e)})

# Editor local: upload somente a partir da origem autorizada e do próprio computador.
EDIT_FOLDER=DATA_DIR/"ESTILO_N1_Editados"
EDIT_FOLDER.mkdir(parents=True,exist_ok=True)
edit_state={"running":False,"finished":False,"error":"","output":"","clips":0}
edit_lock=threading.Lock()
EDIT_STATE_FILE=EDIT_FOLDER/'edit-state.json'

def save_edit_state():
    temporary=EDIT_STATE_FILE.with_suffix('.tmp')
    temporary.write_text(json.dumps(edit_state,ensure_ascii=False),encoding='utf-8')
    os.replace(temporary,EDIT_STATE_FILE)

def restore_edit_state():
    try:
        saved=json.loads(EDIT_STATE_FILE.read_text(encoding='utf-8'))
        if not isinstance(saved,dict): return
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
    return {'api_version':2,'basic': not missing, 'remotion': not missing and remotion_ready,
            'custom': not custom_missing, 'presets': list(PRESETS),'remotion_version':remotion_version,
            'missing': {'basic': missing, 'custom': custom_missing,
                        'remotion': missing + ([] if remotion_ready else ['Remotion (INSTALAR_REMOTION.bat)'])}}
def edit_worker(source, engine="basic", instructions=""):
    target=EDIT_FOLDER/("editado_"+str(time.time_ns())+".mp4")
    log=target.with_suffix('.log')
    try:
        root=Path(__file__).resolve().parent
        with log.open('w',encoding='utf-8') as output_log:
            command=[sys.executable,str(root/'motor_hibrido_n1.py'),'edicao','--engine',engine,'--video',str(source),'--saida',str(target),'--instructions',instructions]
            subprocess.run(command,stdout=output_log,stderr=subprocess.STDOUT,check=True,timeout=7200,
                           env={**os.environ,'PYTHONUTF8':'1','PYTHONIOENCODING':'utf-8'})
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True,timeout=7200)
        if not target.is_file() or not target.stat().st_size: raise RuntimeError('MP4 ausente')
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
        static={'/': 'index.html','/index.html':'index.html','/editor-n1.js':'editor-n1.js','/referencias-n1.js':'referencias-n1.js','/studio.html':'studio.html'}
        pathname=urlparse(self.path).path
        if pathname in static:
            path=Path(__file__).resolve().parent.parent/static[pathname]
            if not path.is_file(): return self.reply(404,{'error':'Interface ausente'})
            content=path.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type','application/javascript; charset=utf-8' if path.suffix=='.js' else 'text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(content)));self.send_header('Cache-Control','no-store')
            self.end_headers();self.wfile.write(content);return
        if pathname=='/favicon.ico':
            self.send_response(204);self.end_headers();return
        if self.path=="/edit-capabilities":
            if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
            return self.reply(200,edit_capabilities())
        if self.path=="/edit-status":
            if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
            with edit_lock: snapshot=dict(edit_state)
            return self.reply(200,{"ok":True,**snapshot})
        if self.path=="/edit-result":
            if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
            with edit_lock: path=Path(edit_state["output"]) if edit_state["output"] else None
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
        if self.path=="/drive-save":
            if not self.allowed():return self.reply(403,{"error":"Origem não autorizada"})
            from urllib.parse import unquote, parse_qs
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<1 or length>1024*1024*1024:return self.reply(413,{"error":"Máximo de 1 GB"})
                name=unquote(self.headers.get("X-Video-Name",""))
                if not name or name in (".","..") or any(c in name for c in '/\\:*?"<>|') or any(ord(c)<32 for c in name) or name.endswith((" ",".")):
                    return self.reply(400,{"error":"Nome inválido"})
                folder=FOLDER/"Google Drive"
                folder.mkdir(exist_ok=True)
                target=folder/name
                import tempfile
                with tempfile.NamedTemporaryFile(dir=folder,delete=False) as out:
                    temp=Path(out.name)
                    try:
                        remaining=length
                        while remaining:
                            chunk=self.rfile.read(min(1024*1024,remaining))
                            if not chunk:raise ValueError("Upload incompleto")
                            out.write(chunk);remaining-=len(chunk)
                    except Exception:
                        out.close();temp.unlink(missing_ok=True);raise
                try:
                    with lock:
                        if target.exists():
                            return self.reply(200,{"ok":True,"skipped":True,"file":str(target)})
                        temp.replace(target)
                    return self.reply(200,{"ok":True,"file":str(target)})
                finally:temp.unlink(missing_ok=True)
            except Exception as exc:return self.reply(400,{"error":str(exc)})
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
            edit_state.update(running=True,finished=False,error="",output="",clips=0,engine=engine,job_id=str(time.time_ns()),log='')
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
    print("Mantenha esta janela aberta durante os downloads.")
    server.serve_forever()
