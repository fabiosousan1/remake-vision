"""Identificação local de publicações individuais, sem aceitar URLs arbitrárias."""
from urllib.parse import urlsplit,parse_qs
import re

GOALS=('Alcance / viral','Engajamento','Autoridade','Vendas')
FORMATS=('Auto','Reels','Stories','Carrosséis','Vídeo')


def identify(raw,format='Auto',goal='Alcance / viral'):
    if not isinstance(raw,str) or len(raw)>2048:raise ValueError('Link inválido ou muito longo.')
    p=urlsplit(raw.strip())
    if p.scheme!='https' or p.username or p.password or p.port not in (None,443):raise ValueError('Use um link HTTPS da publicação.')
    host=(p.hostname or '').lower();path=p.path.rstrip('/');platform=None;kind=None;key=None;canonical=None;short=False
    if host in ('instagram.com','www.instagram.com','m.instagram.com'):
        platform='Instagram'
        m=re.fullmatch(r'/(reel|reels|p|tv)/([A-Za-z0-9_-]+)',path)
        story=re.fullmatch(r'/stories/([A-Za-z0-9_.]+)/([0-9]+)',path)
        if m:
            kind='Reels' if m[1] in ('reel','reels') else 'Auto' if m[1]=='p' else 'Vídeo'
            key=m[2];canonical='https://www.instagram.com/'+('reel' if m[1] in ('reel','reels') else m[1])+'/'+key+'/'
        elif story:kind='Stories';key=story[2];canonical='https://www.instagram.com'+path+'/'
    elif host in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be','www.youtu.be'):
        platform='YouTube';kind='Vídeo'
        if 'youtu.be' in host:key=path.lstrip('/')
        elif path=='/watch':key=parse_qs(p.query).get('v',[''])[0]
        else:
            m=re.fullmatch(r'/(shorts|live)/([A-Za-z0-9_-]{11})',path)
            if m:key=m[2];kind='Reels' if m[1]=='shorts' else 'Vídeo'
        if key and re.fullmatch(r'[A-Za-z0-9_-]{11}',key):canonical='https://www.youtube.com/watch?v='+key
    elif host in ('tiktok.com','www.tiktok.com','m.tiktok.com','vm.tiktok.com','vt.tiktok.com'):
        platform='TikTok';m=re.fullmatch(r'/@([A-Za-z0-9_.]+)/(video|photo)/([0-9]+)',path)
        if m:kind='Reels' if m[2]=='video' else 'Carrosséis';key=m[3];canonical='https://www.tiktok.com'+path
        elif host in ('vm.tiktok.com','vt.tiktok.com') and re.fullmatch(r'/[A-Za-z0-9]+',path):
            short=True;key=path.lstrip('/');kind='Auto';canonical='https://'+host+path+'/'
        elif re.fullmatch(r'/t/[A-Za-z0-9]+',path):short=True;key=path.split('/')[-1];kind='Auto';canonical='https://www.tiktok.com'+path+'/'
    elif host in ('pinterest.com','www.pinterest.com','br.pinterest.com','pt.pinterest.com','pinterest.com.br','www.pinterest.com.br','pin.it'):
        platform='Pinterest';kind='Auto';m=re.fullmatch(r'/pin/([0-9]+)',path)
        if m:key=m[1];canonical='https://www.pinterest.com/pin/'+key+'/'
        elif host=='pin.it' and re.fullmatch(r'/[A-Za-z0-9]+',path):short=True;key=path.lstrip('/');canonical='https://pin.it/'+key+'/'
    elif host in ('facebook.com','www.facebook.com','m.facebook.com','fb.com','fb.watch') and path:
        platform='Facebook';kind='Auto';key=parse_qs(p.query).get('v',[path.strip('/').replace('/','-')[:120]])[0];canonical='https://'+host+path+('?' +p.query if p.query else '')
    if not canonical:raise ValueError('Use o link de um vídeo, Story, Pin ou publicação individual das plataformas disponíveis.')
    if format not in FORMATS or goal not in GOALS:raise ValueError('Formato ou objetivo inválido.')
    code={'Instagram':'IG','TikTok':'TT','Pinterest':'PIN','YouTube':'YT','Facebook':'FB'}[platform]+('-SHORT' if short else '')+('-STORY' if platform=='Instagram' and kind=='Stories' else '')+'-'+key
    return {'url':canonical,'platform':platform,'code':code,'format':format if format!='Auto' else kind,'goal':goal,'short':short,'supported':platform!='Facebook'}


def batch(payload):
    rows=payload.get('items') if isinstance(payload,dict) else None
    if not isinstance(rows,list) or not 1<=len(rows)<=30:raise ValueError('Envie de 1 a 30 referências por lote.')
    result={}
    for row in rows:
        if not isinstance(row,dict):raise ValueError('Referência inválida.')
        item=identify(row.get('url'),row.get('format','Auto'),row.get('goal','Alcance / viral'))
        if not item['supported']:raise ValueError('Facebook continua disponível para consulta manual; análise automática integra Instagram, TikTok, Pinterest e YouTube.')
        result.setdefault(item['platform']+':'+item['code'],item)
    return list(result.values())
