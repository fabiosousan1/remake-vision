"""Trilhas instrumentais originais e efeitos sincronizados, com FFmpeg existente.

O mix copia o vídeo sem recodificação. A música é reduzida automaticamente durante
a fala. Não baixa músicas nem depende de serviços, credenciais ou novas bibliotecas.
"""
from pathlib import Path
import argparse
import json
import math
import os
import subprocess
import tempfile
import uuid
import wave
import numpy as np
from midia_n1 import probe, validate_output

RATE=32000
STYLES=('suave','energetica','cinematografica')


def audio_controls(value):
    if value is None:return None
    if not isinstance(value,dict) or set(value)-{'music','sfx','style'}:
        raise ValueError('Opções de áudio inválidas.')
    if type(value.get('music')) is not bool or type(value.get('sfx')) is not bool or value.get('style','suave') not in STYLES:
        raise ValueError('Escolha música, efeitos e um estilo de trilha válido.')
    return {'music':value['music'],'sfx':value['sfx'],'style':value.get('style','suave')}


def requested(instructions):
    from instrucoes_n1 import validate
    opts=validate(instructions)
    style=next((s for s in STYLES if 'musica_'+s in opts),'suave')
    return {'music':'trilha' in opts,'sfx':'sfx' in opts,'style':style}


def describe_audio(plan):
    audio=requested(plan['instructions'])
    plan={**plan,'audio':audio}
    if audio['music'] or audio['sfx']:
        plan['warnings']=[w for w in plan['warnings'] if 'não adiciona música' not in w.lower()]
        if audio['music']:plan['applied']=[*plan['applied'],'Trilha instrumental original; volume reduzido automaticamente durante a fala']
        if audio['sfx']:plan['applied']=[*plan['applied'],'Efeitos sonoros sincronizados às cenas e entradas dos elementos']
        plan['applied']=list(dict.fromkeys(plan['applied']))
    return plan


def write_wav(path,samples):
    samples=np.asarray(samples,dtype=np.float32)
    with wave.open(str(path),'wb') as output:
        output.setnchannels(2);output.setsampwidth(2);output.setframerate(RATE)
        output.writeframes((np.clip(samples,-.98,.98)*32767).astype('<i2').tobytes())


def add_note(track,start,duration,midi,gain,pan=0,pluck=False):
    offset=round(start*RATE);count=min(round(duration*RATE),len(track)-offset)
    if count<=0:return
    t=np.arange(count,dtype=np.float32)/RATE
    frequency=440*2**((midi-69)/12)
    envelope=(1-np.exp(-t/(.008 if pluck else .18)))*np.minimum(1,(duration-t)/(.09 if pluck else .3))
    if pluck:envelope*=np.exp(-t*5)
    tone=(np.sin(2*np.pi*frequency*t)+.17*np.sin(4*np.pi*frequency*t))*.8*envelope*gain
    track[offset:offset+count,0]+=tone*math.sqrt((1-pan)/2)
    track[offset:offset+count,1]+=tone*math.sqrt((1+pan)/2)


def make_music(path,style='suave'):
    if style not in STYLES:raise ValueError('Estilo de música inválido.')
    bpm={'suave':92,'energetica':116,'cinematografica':76}[style]
    beat=60/bpm;bar=4*beat;duration=8*bar
    track=np.zeros((round(duration*RATE),2),np.float32)
    chords=[(57,60,64),(53,57,60),(48,52,55),(55,59,62)]
    for n in range(8):
        chord=chords[n%4];start=n*bar
        for i,note in enumerate(chord):add_note(track,start,bar,note,.12 if style=='cinematografica' else .08,(i-1)*.5)
        add_note(track,start,bar,chord[0]-12,.12)
        if style!='cinematografica':
            for i in range(8):add_note(track,start+i*beat/2,beat*.9,chord[i%3]+12,.15 if style=='energetica' else .09,(-1)**i*.3,True)
        for i in range(4):
            offset=round((start+i*beat)*RATE);length=min(round(.17*RATE),len(track)-offset)
            t=np.arange(length,dtype=np.float32)/RATE
            kick=np.sin(2*np.pi*(50*t+7*(1-np.exp(-t*30))))*np.exp(-t*32)
            track[offset:offset+length]+=kick[:,None]*(.12 if style=='energetica' else .045)
    peak=max(.001,float(np.max(np.abs(track))))
    track*=.75/peak
    # O loop tem início e fim suaves, sem clique de emenda.
    fade=min(round(.08*RATE),len(track)//2)
    track[:fade]*=np.linspace(0,1,fade,dtype=np.float32)[:,None]
    track[-fade:]*=np.linspace(1,0,fade,dtype=np.float32)[:,None]
    write_wav(path,track)
    return {'style':style,'bpm':bpm,'loop_seconds':duration,'origin':'Composição instrumental original VISION'}


def cue_plan(duration,scene_plan=None):
    if isinstance((scene_plan or {}).get('audioCues'),list):
        cues=scene_plan['audioCues']
        if any(not isinstance(c,dict) or c.get('kind') not in ('whoosh','pop','tick','impact') or not isinstance(c.get('time'),(int,float)) or not math.isfinite(c['time']) or not 0<=c['time']<duration for c in cues):raise ValueError('Marcações de som inválidas.')
        return cues
    cues=[]
    scenes=(scene_plan or {}).get('scenes',[])
    if not scenes:scenes=[{'start':0,'end':duration,'kind':'opening'}]
    for scene in scenes:
        start=float(scene['start']);end=min(duration,float(scene['end']))
        if not math.isfinite(start) or not math.isfinite(end) or not 0<=start<end<=duration:raise ValueError('Cena inválida para sonorização.')
        if start+.08<end:cues.append({'time':round(start+.04,3),'kind':'whoosh' if start else 'impact','pan':0})
        items=scene.get('items',[])
        for i in range(min(3,len(items))):
            delay={'flow':.12,'compare':.16,'checklist':.1}.get(scene.get('kind'),.12)
            when=start+i*delay
            if when<end-.08:cues.append({'time':round(when,3),'kind':'pop','pan':(i-1)*.35})
    return cues


def make_sfx(path,duration,cues):
    track=np.zeros((math.ceil(duration*RATE),2),np.float32)
    rng=np.random.default_rng(1101)
    for cue in cues:
        offset=round(cue['time']*RATE)
        length=min(round((.22 if cue['kind']=='whoosh' else .13)*RATE),len(track)-offset)
        if length<=0:continue
        t=np.arange(length,dtype=np.float32)/RATE
        if cue['kind']=='whoosh':
            noise=rng.standard_normal(length).astype(np.float32)
            noise=np.convolve(noise,np.ones(7,dtype=np.float32)/7,mode='same')
            value=noise*np.sin(np.pi*np.arange(length)/length)**2*.5
        else:
            frequency=1100 if cue['kind']=='tick' else 520 if cue['kind']=='pop' else 110
            value=np.sin(2*np.pi*(frequency*t-100*t*t))*np.exp(-t*(45 if cue['kind']=='pop' else 28))*.6
            value*=np.minimum(1,t/.004)
        pan=cue.get('pan',0)
        track[offset:offset+length,0]+=value*math.sqrt((1-pan)/2)
        track[offset:offset+length,1]+=value*math.sqrt((1+pan)/2)
    write_wav(path,track)


def mix_video(video,output,instructions='trilha sonora, efeitos sonoros',scene_plan=None):
    source,target=validate_output(video,output)
    config=requested(instructions)
    if not (config['music'] or config['sfx']):raise ValueError('Ative música ou efeitos sonoros para criar a mixagem.')
    data=probe(source);duration=float(data['format']['duration'])
    if scene_plan is None:
        path=source.with_suffix('.modelo.json')
        if path.is_file():scene_plan=json.loads(path.read_text(encoding='utf-8'))
    cues=cue_plan(duration,scene_plan) if config['sfx'] else []
    has_voice=any(s['codec_type']=='audio' for s in data['streams'])
    with tempfile.TemporaryDirectory(prefix='vision_audio_') as tmp:
        folder=Path(tmp);music=folder/'music.wav';sfx=folder/'sfx.wav'
        music_info=make_music(music,config['style'])
        make_sfx(sfx,duration,cues)
        # Reserva de cauda para os filtros de normalização liberarem a última
        # sílaba; somente depois do mix o áudio é limitado à duração do vídeo.
        voice=f'[0:a]apad=whole_dur={duration+1},loudnorm=I=-16:TP=-3:LRA=11,aresample=48000,aformat=channel_layouts=stereo,asplit=3[voice][side][fxside];' if has_voice else f'anullsrc=r=48000:cl=stereo,atrim=duration={duration+1},asplit=3[voice][side][fxside];'
        graph=(voice+f'[1:a]aresample=48000,volume={.18 if config["music"] else 0},afade=t=in:d=0.5,'
               f'afade=t=out:st={max(0,duration-.7):.4f}:d=0.7[music];'
               '[music][side]sidechaincompress=threshold=.06:ratio=6:attack=15:release=300[bed];'
               f'[2:a]aresample=48000,volume={.25 if config["sfx"] else 0}[fx];'
               f'[fx][fxside]sidechaincompress=threshold=.09:ratio=3:attack=5:release=120[duckfx];'
               f'[voice][bed][duckfx]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,atrim=duration={duration}[audio]')
        subprocess.run(['ffmpeg','-nostdin','-n','-v','error','-i',str(source),'-stream_loop','-1','-i',str(music),'-i',str(sfx),
                        '-filter_complex',graph,'-map','0:v:0','-map','[audio]','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000',
                        '-t',str(duration),'-movflags','+faststart',str(target)],check=True,timeout=1800)
    result=probe(target)
    if abs(float(result['format']['duration'])-duration)>.15:raise ValueError('A sonorização alterou a duração do vídeo.')
    audio_stream=next(s for s in result['streams'] if s['codec_type']=='audio')
    if float(audio_stream.get('duration',duration))<duration-.05:raise ValueError('A sonorização encurtou a faixa de áudio.')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True,timeout=7200)
    report={'music':config['music'],'sfx':config['sfx'],'style':config['style'],'music_asset':music_info if config['music'] else None,
            'effects':cues,'voice':'Fala contínua, sem cortes; volume normalizado e música reduzida durante a fala',
            'cue_policy':'Entradas das cenas e elementos do modelo' if (scene_plan or {}).get('scenes') else 'Som de abertura; este modo não forneceu marcações de cena',
            'video':'Fluxo de vídeo copiado sem recodificação','duration':duration,'music_gain':.18,'sfx_gain':.25,'target_lufs':-16,'target_true_peak_db':-2}
    target.with_suffix('.audio.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report


def apply_audio(target,instructions):
    config=requested(instructions)
    if not (config['music'] or config['sfx']):return None
    print('N1_PROGRESS '+json.dumps({'phase':'sonorizando','percent':0}),flush=True)
    target=Path(target);temporary=target.with_name(target.stem+'.sound-'+uuid.uuid4().hex+'.mp4')
    try:
        report=mix_video(target,temporary,instructions)
        os.replace(temporary,target)
        os.replace(temporary.with_suffix('.audio.json'),target.with_suffix('.audio.json'))
        for suffix in ('.json','.modelo.json'):
            sidecar=target.with_suffix(suffix)
            if sidecar.is_file():
                saved=json.loads(sidecar.read_text(encoding='utf-8'))
                saved['audioMix']=report
                if suffix=='.modelo.json':saved['audioPolicy']=report['voice']
                sidecar.write_text(json.dumps(saved,ensure_ascii=False,indent=2),encoding='utf-8')
        print('N1_PROGRESS '+json.dumps({'phase':'sonorizando','percent':100}),flush=True)
        return report
    finally:
        temporary.unlink(missing_ok=True)
        temporary.with_suffix('.audio.json').unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('video');parser.add_argument('output')
    parser.add_argument('--instructions',default='trilha sonora, efeitos sonoros')
    args=parser.parse_args()
    print(json.dumps(mix_video(args.video,args.output,args.instructions),ensure_ascii=False))
