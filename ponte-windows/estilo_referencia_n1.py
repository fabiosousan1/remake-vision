"""Medições visuais locais; não identifica pessoas nem copia falas da referência."""
from pathlib import Path
import hashlib
import cv2
import numpy as np


def analyze_reference(path):
    path=Path(path)
    capture=cv2.VideoCapture(str(path))
    try:
        fps=capture.get(cv2.CAP_PROP_FPS);count=capture.get(cv2.CAP_PROP_FRAME_COUNT)
        if fps<=0 or count<=0:raise ValueError('Referência sem vídeo legível.')
        duration=count/fps;interval=max(.15,duration/600)
        detector=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
        previous=None;cuts=[];movement=[];borders=[];colors=[];saturation=[];contrast=[];face_samples=[]; timeline=[]; luminance=[]
        for index,t in enumerate(np.arange(0,duration,interval)):
            capture.set(cv2.CAP_PROP_POS_MSEC,float(t)*1000)
            ok,frame=capture.read()
            if not ok:continue
            small=cv2.resize(frame,(96,96));hsv=cv2.cvtColor(small,cv2.COLOR_BGR2HSV)
            gray=cv2.cvtColor(small,cv2.COLOR_BGR2GRAY)
            difference=0.0
            if previous is not None:
                difference=float(cv2.absdiff(small,previous).mean())
                if difference>22 and (not cuts or t-cuts[-1]>.35):cuts.append(round(float(t),3))
                else:movement.append(difference)
            previous=small
            borders.append(np.concatenate([small[:10].reshape(-1,3),small[:,:7].reshape(-1,3),small[:,-7:].reshape(-1,3)]))
            selected=small[(hsv[:,:,1]>90)&(hsv[:,:,2]>90)]
            if len(selected):colors.append(selected[::max(1,len(selected)//350)])
            saturation.append(float(hsv[:,:,1].mean()));contrast.append(float(gray.std()));luminance.append(float(gray.mean()))
            timeline.append({'tempo':round(float(t),3),'mudanca':round(difference,2),'luz':round(luminance[-1],2),'contraste':round(contrast[-1],2),'saturacao':round(saturation[-1],2)})
            if index%max(4,round(2/interval))==0:
                height=max(64,min(480,int(frame.shape[0]*240/frame.shape[1])))
                face_frame=cv2.resize(frame,(240,height))
                faces=detector.detectMultiScale(cv2.cvtColor(face_frame,cv2.COLOR_BGR2GRAY),1.12,4,minSize=(18,18))
                face_samples.append(len(faces))
        if not borders:raise ValueError('Referência sem quadros decodificáveis.')
        border_pixels=np.concatenate(borders)
        dark=border_pixels[border_pixels.mean(axis=1)<100]
        background=np.median(dark if len(dark)>100 else border_pixels,axis=0)[::-1]
        background=np.clip(background,12,48).astype(int)
        accent=np.array([242,140,40])
        if colors:
            pixels=np.concatenate(colors)[:,::-1]
            bins=pixels//24
            values,counts=np.unique(bins,axis=0,return_counts=True)
            dominant=values[int(np.argmax(counts))]
            accent=np.median(pixels[np.all(bins==dominant,axis=1)],axis=0).astype(int)
        gaps=np.diff([0,*cuts,duration]) if cuts else np.array([])
        gaps=gaps[gaps>=.8]
        rhythm=float(np.clip(np.median(gaps) if len(gaps) else 4.5,1.5,6))
        multiple_faces=sum(n>=2 for n in face_samples)/max(1,len(face_samples))
        boundaries=[0.0,*[x for x in cuts if 0<x<duration],duration]
        scenes=[]
        for start,end in zip(boundaries,boundaries[1:]):
            samples=[x for x in timeline if start<=x['tempo']<end]
            if not samples:continue
            scenes.append({'inicio':round(start,3),'fim':round(end,3),'luz':round(float(np.mean([x['luz'] for x in samples])),2),'contraste':round(float(np.mean([x['contraste'] for x in samples])),2),'saturacao':round(float(np.mean([x['saturacao'] for x in samples])),2),'movimento':round(float(np.mean([x['mudanca'] for x in samples])),2)})
        return {'arquivo':path.name,'cenas_candidatas':scenes,'luminancia_media':round(float(np.mean(luminance)),2),'contraste_medido':round(float(np.mean(contrast)),2),'saturacao_medida':round(float(np.mean(saturation)),2),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'duracao':round(duration,3),'amostras':len(borders),'intervalo_amostragem':round(interval,3),
                'fundo':''.join(f'{c:02X}' for c in background),'destaque':''.join(f'{c:02X}' for c in accent),
                'ritmo':round(rhythm,3),'cortes_candidatos':cuts,'mudancas_candidatas':len(cuts),
                'saturacao':round(float(np.clip(.9+np.mean(saturation)/640,.9,1.15)),3),
                'contraste':round(float(np.clip(.95+np.mean(contrast)/450,.95,1.12)),3),
                'zoom_max':round(1.01+min(.04,float(np.mean(movement))/400 if movement else 0),4),
                'layout':'painel' if multiple_faces>=.1 else 'inteiro',
                'amostras_multiplos_rostos':round(multiple_faces,3),'metodo':'medicoes visuais heuristicas'}
    finally:capture.release()


def analyze_references(paths):
    if not paths:raise ValueError('Selecione pelo menos um vídeo de referência.')
    profiles=[analyze_reference(path) for path in paths]
    result={key:round(float(np.median([p[key] for p in profiles])),4)
            for key in ('ritmo','saturacao','contraste','zoom_max')}
    result.update(fundo=profiles[0]['fundo'],destaque=profiles[0]['destaque'],
                  layout='painel' if sum(p['layout']=='painel' for p in profiles)>len(profiles)/2 else 'inteiro',
                  referencias=profiles,cenas_candidatas=profiles[0]['cenas_candidatas'],duracao_referencia=profiles[0]['duracao'],luminancia_media=profiles[0]['luminancia_media'],contraste_medido=profiles[0]['contraste_medido'],saturacao_medida=profiles[0]['saturacao_medida'],metodo='medicoes visuais heuristicas por cenas candidatas',
                  limites=['Não reproduz efeitos 3D, cenários, pessoas ou falas das referências.',
                           'A primeira referência define a paleta; ritmo, cor e movimento agregam as medições do conjunto.'])
    return result
