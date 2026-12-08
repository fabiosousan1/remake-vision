"""Fila isolada da edição: uma busca/análise de referências por vez."""
from pathlib import Path
import copy,json,threading,time
from links_sociais_n1 import batch
from referencias_sociais_n1 import analyze,search_youtube


class SocialJobs:
    def __init__(self,root):
        self.root=Path(root);self.lock=threading.Lock();self.state={'running':False,'finished':False,'items':[]}
        self.state_file=self.root/'social-state.json'
        try:
            saved=json.loads(self.state_file.read_text(encoding='utf-8'))
            if isinstance(saved,dict):
                self.state=saved
                if saved.get('running'):self.state.update(running=False,finished=True,error='Análise interrompida ao encerrar a ponte. Envie o lote novamente.')
        except (OSError,ValueError):pass

    def snapshot(self):
        with self.lock:return copy.deepcopy(self.state)

    def save(self):
        self.root.mkdir(parents=True,exist_ok=True)
        temporary=self.state_file.with_suffix('.tmp');temporary.write_text(json.dumps(self.state,ensure_ascii=False),encoding='utf-8');temporary.replace(self.state_file)

    def start(self,payload):
        if not isinstance(payload,dict):raise ValueError('Pedido inválido.')
        mode=payload.get('mode','analyze')
        if mode=='search':
            queries=payload.get('queries',[payload.get('query')])
            if not isinstance(queries,list) or not 1<=len(queries)<=3 or any(not isinstance(query,str) or not 3<=len(query.strip())<=200 for query in queries):raise ValueError('Informe de um a três temas, com 3 a 200 caracteres cada.')
            items=[]
        elif mode=='analyze':items=batch(payload);queries=[]
        else:raise ValueError('Operação de referência inválida.')
        with self.lock:
            if self.state.get('running'):raise RuntimeError('Já existe uma busca ou análise em andamento.')
            self.state={'job_id':str(time.time_ns()),'running':True,'finished':False,'mode':mode,'queries':queries,'items':[{'reference':item,'status':'queued'} for item in items],'done':0,'total':len(items),'error':''}
            self.save();job_id=self.state['job_id']
        threading.Thread(target=self.worker,args=(mode,queries),daemon=True).start()
        return job_id

    def worker(self,mode,queries):
        try:
            if mode=='search':
                unique={}
                for query in queries:
                    for row in search_youtube(query,limit=3 if len(queries)>1 else 5):unique.setdefault(row['code'],{**row,'theme':query})
                results=list(unique.values())
                with self.lock:self.state.update(results=results,done=len(results),total=len(results))
            else:
                for index,row in enumerate(self.state['items']):
                    with self.lock:row['status']='running';self.save()
                    try:
                        report=analyze(row['reference'],self.root)
                        with self.lock:row.update(status='completed',report=report)
                    except Exception as error:
                        with self.lock:row.update(status='unavailable',error=str(error)[-700:],fallback='Abra o link original ou importe um arquivo autorizado. Não é possível contornar login, privacidade ou expiração.')
                    with self.lock:self.state['done']=index+1;self.save()
        except Exception as error:
            with self.lock:self.state['error']=str(error)[-700:]
        finally:
            with self.lock:self.state.update(running=False,finished=True);self.save()
