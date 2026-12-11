"""Catálogo dos modelos instalados e informações honestas para a interface."""
from pathlib import Path
import copy
import hashlib
import json
from modelo_infografico_n1 import template as infographic_template, describe_plan as infographic_plan


def analyze_batch(references, engine):
    """Reutiliza medições reais só quando o conteúdo completo coincide com o cache."""
    if engine=='reference' and len(references)==1:
        with Path(references[0]).open('rb') as stream:
            digest=hashlib.file_digest(stream,'sha256').hexdigest()
        model=next((m for m in installed() if m['referenceSha256']==digest),{})
        cached=model.get('referenceProfile')
        if model and cached and cached['referencias'][0]['sha256']==digest:
            profile=copy.deepcopy(cached)
            profile['referencias'][0]['arquivo']=Path(references[0]).name
            profile['metodo']='Medições reais em cache por SHA-256; composição definida pelo modelo'
            profile['analysis_cache_hit']=True
            return profile
    from estilo_referencia_n1 import analyze_references
    return analyze_references(references)


def installed():
    models=[infographic_template()]
    cards=Path(__file__).resolve().parent/'templates/cards-claro-escuro.json'
    if cards.is_file():models.append(json.loads(cards.read_text(encoding='utf-8')))
    legacy=Path(__file__).resolve().parent/'remotion/templates/viral-hooks-7.json'
    if legacy.is_file(): models.append(json.loads(legacy.read_text(encoding='utf-8')))
    return models


def public_models(ffmpeg_ready, remotion_ready):
    return [{'id':m['id'],'name':m['name'],'reference_sha256':m['referenceSha256'],
             'available':ffmpeg_ready if m.get('runtime')=='ffmpeg' or m['id']==infographic_template()['id'] else remotion_ready,
             'runtime':'ffmpeg' if m.get('runtime')=='ffmpeg' or m['id']==infographic_template()['id'] else 'remotion'} for m in installed()]


def describe_plan(plan, digest):
    plan=infographic_plan(plan,digest)
    if (Path(__file__).resolve().parent/'modelo_cards_n1.py').is_file():
        from modelo_cards_n1 import describe_plan as cards_plan
        plan=cards_plan(plan,digest)
    if plan.get('model')!=infographic_template()['id'] and (Path(__file__).resolve().parent/'modelo_cenas_n1.py').is_file():
        from modelo_cenas_n1 import describe_plan as legacy_plan
        plan=legacy_plan(plan,digest)
    from sonorizacao_n1 import describe_audio
    return describe_audio(plan)


def annotate_profile(profile, engine):
    if engine!='reference' or not profile.get('referencias'):return profile
    digest=profile['referencias'][0].get('sha256')
    model=next((m for m in installed() if m['referenceSha256']==digest),None)
    if model:
        infographic=model['id']==infographic_template()['id']
        profile['scene_model']={'id':model['id'],'name':model['name'],
                                'note':'Primeira referência reconhecida; cenas com camadas e voz original contínua.'}
        if infographic or model.get('runtime')=='ffmpeg':
            profile.update(layout='painel',fundo=model['palette']['background'],destaque=model['palette']['accent'])
    return profile


def scene_details(target):
    path=Path(target).with_suffix('.modelo.json')
    if not path.is_file():return None
    plan=json.loads(path.read_text(encoding='utf-8'))
    if plan.get('compositionId') not in ('N1SceneModel','N1Infographic','N1ReferenceCards'):return None
    return {'model':plan['templateId'],'timing':plan['timingPolicy'],
            'scenes':[{key:s[key] for key in ('title','start','end','layers')} for s in plan['scenes']]}
