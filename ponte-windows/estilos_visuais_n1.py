"""Catálogo original e contrato dos controles visuais executados pelo VISION."""

CAPTIONS={
    'destaque':{'name':'Destaque','command':'legendas destaque','token':'caption_highlight','description':'Frases curtas com a palavra falada em destaque.'},
    'pop':{'name':'Pop','command':'legendas pop','token':'caption_pop','description':'Uma palavra por vez, com entrada em escala.'},
    'caixa':{'name':'Caixa','command':'legendas caixa','token':'caption_box','description':'Frase sobre fundo escuro para aumentar o contraste.'},
    'discreta':{'name':'Discretas','command':'legendas discretas','token':'caption_subtle','description':'Texto menor, sem destaque individual.'},
}
MOTIONS={
    'referencia':{'name':'Padrão do modelo','duration':.35,'presenter_offset':30,'avatar_offset':20},
    'suave':{'name':'Suave','command':'movimento suave','token':'move_soft','duration':.55,'presenter_offset':14,'avatar_offset':10},
    'dinamico':{'name':'Dinâmico','command':'movimento dinamico','token':'move_dynamic','duration':.25,'presenter_offset':46,'avatar_offset':32},
    'nenhum':{'name':'Sem movimento','command':'sem movimento','token':'move_off','duration':0,'presenter_offset':0,'avatar_offset':0},
}
VISUAL_ALIASES={v['command']:v['token'] for table in (CAPTIONS,MOTIONS) for v in table.values() if 'command' in v}
VISUAL_NAMES={v:k for k,v in VISUAL_ALIASES.items()}
VISUAL_KEYS=set(VISUAL_NAMES)


def configuration(options,base_motion=True):
    picked=[]
    for table,label,default in ((CAPTIONS,'estilo de legenda','destaque'),(MOTIONS,'perfil de movimento','referencia')):
        matches=[key for key,value in table.items() if value.get('token') in options]
        if len(matches)>1:raise ValueError('Escolha apenas um '+label+'.')
        picked.append(matches[0] if matches else default)
    caption,motion=picked
    enabled=False if motion=='nenhum' else bool(base_motion) if motion=='referencia' else True
    params=MOTIONS[motion]
    return {'version':1,'caption':caption,'caption_name':CAPTIONS[caption]['name'],
            'motion':motion,'motion_name':params['name'],'motion_enabled':enabled,
            'entry_duration':params['duration'] if enabled else 0,
            'presenter_offset':params['presenter_offset'] if enabled else 0,
            'avatar_offset':params['avatar_offset'] if enabled else 0}


def catalog():
    return {'version':1,'supported_models':['cards-recorte-v2'],
            'captions':[{'id':k,**{a:b for a,b in v.items() if a!='token'}} for k,v in CAPTIONS.items()],
            'motions':[{'id':k,'name':v['name'],'command':v.get('command','')} for k,v in MOTIONS.items()]}


def controls(value):
    if not isinstance(value,dict) or set(value)!={'caption','motion'}:raise ValueError('Controles visuais inválidos.')
    if not isinstance(value['caption'],str) or value['caption'] not in CAPTIONS:raise ValueError('Estilo de legenda inválido.')
    if not isinstance(value['motion'],str) or value['motion'] not in MOTIONS:raise ValueError('Perfil de movimento inválido.')
    return dict(value)
