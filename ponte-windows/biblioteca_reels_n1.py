"""Catálogo somente leitura das pastas de referência conhecidas."""
from pathlib import Path
import hashlib
import json
import os
import re
import threading
import unicodedata
from midia_n1 import probe


class ReferenceLibrary:
    def __init__(self,roots):
        self.roots=[Path(root).resolve() for root in roots]
        self.cache={}
        self.valid_cache={}
        self.lock=threading.Lock()
        try:self.labels=json.loads(Path(__file__).with_name('catalogo_reels_n1.json').read_text(encoding='utf-8')).get('videos',{})
        except (OSError,ValueError):self.labels={}

    def files(self):
        for root in self.roots:
            if not root.is_dir():continue
            for folder,dirs,names in os.walk(root,followlinks=False):
                dirs[:]=[name for name in dirs if not (Path(folder)/name).is_symlink()
                         and not getattr(Path(folder)/name,'is_junction',lambda:False)()]
                for name in sorted(names,key=str.lower):
                    path=Path(folder)/name
                    if path.suffix.lower()!='.mp4' or path.is_symlink():continue
                    resolved=path.resolve()
                    if resolved.is_relative_to(root):yield root,resolved

    def duplicates(self):
        return {key:value['duplicateOf'] for key,value in self.labels.items()
                if isinstance(value,dict) and re.fullmatch(r'[0-9a-f]{64}',key)
                and re.fullmatch(r'[0-9a-f]{64}',str(value.get('duplicateOf','')))}

    def identity(self,digest):
        aliases=self.duplicates();seen=set()
        while digest in aliases and digest not in seen:
            seen.add(digest);digest=aliases[digest]
        return digest

    def scan(self,deduplicate=True):
        with self.lock:
            videos={};cache={}
            for root,path in self.files():
                try:
                    stat=path.stat()
                    if not stat.st_size:continue
                    key=(str(path),stat.st_size,stat.st_mtime_ns)
                    if key not in self.valid_cache:
                        try:
                            with path.open('rb') as source:header=source.read(12)
                            if len(header)<12 or header[4:8]!=b'ftyp':raise ValueError('MP4 inválido')
                            probe(path);self.valid_cache[key]=True
                        except Exception:
                            self.valid_cache[key]=False
                    if not self.valid_cache[key]:continue
                    digest=self.cache.get(key)
                    if digest is None:
                        hasher=hashlib.sha256()
                        with path.open('rb') as source:
                            for chunk in iter(lambda:source.read(1024*1024),b''):hasher.update(chunk)
                        digest=hasher.hexdigest()
                    cache[key]=digest
                    normalized=''.join(c for c in unicodedata.normalize('NFKD',str(path.relative_to(root)).lower()) if not unicodedata.combining(c))
                    goal=next((label for word,label in [('autoridade','Autoridade'),('engajamento','Engajamento'),('vendas','Vendas'),('viral','Alcance / viral'),('alcance','Alcance / viral')] if word in normalized),'Geral')
                    label=self.labels.get(digest,{})
                    if goal=='Geral' and label.get('goal') in ('Alcance / viral','Autoridade','Engajamento','Vendas'):goal=label['goal']
                    format='Reels';source_url=None;title=label.get('title','')
                    report_path=path.parent.parent/'analysis.json'
                    if path.parent.name=='media' and report_path.is_file() and not report_path.is_symlink() and report_path.stat().st_size<=2*1024*1024:
                        try:
                            report=json.loads(report_path.read_text(encoding='utf-8'));reference=report.get('reference',{})
                            if any(row.get('sha256')==digest for row in report.get('observations',[])):
                                if goal=='Geral' and reference.get('goal') in ('Alcance / viral','Autoridade','Engajamento','Vendas'):goal=reference['goal']
                                if reference.get('format') in ('Reels','Stories','Carrosséis','Vídeo'):format=reference['format']
                                source_url=reference.get('url');title=title or str(report.get('metadata',{}).get('title') or '')[:250]
                        except (OSError,ValueError,TypeError,AttributeError):pass
                    identity=self.identity(digest);key=identity if deduplicate else digest
                    candidate={'id':digest,'duplicate_key':identity,'name':path.name,'goal':goal,'format':format,'source_url':source_url,'size':stat.st_size,'path':path,'title':title}
                    previous=videos.get(key)
                    if previous is None or (digest==identity,goal!='Geral')>(previous['id']==identity,previous['goal']!='Geral'):
                        videos[key]=candidate
                except OSError:continue
            self.cache=cache
            self.valid_cache={key:value for key,value in self.valid_cache.items() if key in cache or not value}
            return list(videos.values())

    def public(self):
        rows=self.scan()
        internal=re.compile(r'(?i)(pinterest_|snapinsta|\.mp4$|^[0-9a-f]{32,}$|^(?:ig|yt|tt)-[a-z0-9_-]{6,}$)')
        for index,row in enumerate(rows,1):
            title=str(row.get('title') or '').strip()
            row['title']=title if title and not internal.search(title) else f'Referência de Reel {index}'
            row['url']='/reference-library/'+row['id']+'.mp4'
        return [{key:value for key,value in row.items() if key!='path'} for row in rows]

    def find(self,token):
        if not re.fullmatch(r'[0-9a-f]{64}',token):return None
        return next((row['path'] for row in self.scan(deduplicate=False) if row['id']==token),None)


def stream_video(handler,path):
    """Range permite buscar e reproduzir sem baixar todo o MP4."""
    size=path.stat().st_size;start=0;end=size-1
    request=handler.headers.get('Range')
    if request:
        match=re.fullmatch(r'bytes=(\d*)-(\d*)',request)
        if match and any(match.groups()):
            first,last=match.groups()
            if first:
                start=int(first);end=min(int(last),size-1) if last else size-1
            else:start=max(0,size-int(last))
        else:start=size
        if start>=size or start>end:
            handler.send_response(416);handler.headers_cors()
            handler.send_header('Content-Range',f'bytes */{size}')
            handler.send_header('Content-Length','0');handler.end_headers();return
    handler.send_response(206 if request else 200);handler.headers_cors()
    handler.send_header('Content-Type','video/mp4')
    handler.send_header('Accept-Ranges','bytes')
    handler.send_header('Content-Length',str(end-start+1))
    if request:handler.send_header('Content-Range',f'bytes {start}-{end}/{size}')
    handler.end_headers()
    try:
        with path.open('rb') as source:
            source.seek(start);remaining=end-start+1
            while remaining:
                chunk=source.read(min(1024*1024,remaining))
                if not chunk:break
                handler.wfile.write(chunk);remaining-=len(chunk)
    except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
