import unicodedata

MAX_INSTRUCTIONS = 2000
UNSUPPORTED = {'trilha', 'sfx', 'broll', 'split'}

PRESETS = {'cinematografico': {'cinema','laranja','zoom','frases','audio','motion','transicoes'}, 'educativo': {'laranja','frases','audio','motion'}, 'premium': {'cinema','laranja','zoom','frases','audio','motion','transicoes'}}
ALIASES = {'cinema':'cinema','cor laranja':'laranja','laranja':'laranja','sem verde':'laranja','zoom':'zoom','legendas por frases':'frases','audio profissional':'audio','motion graphics':'motion','titulos animados':'motion','transicoes':'transicoes','trilha sonora':'trilha','efeitos sonoros':'sfx','b-roll':'broll','tela dividida':'split'}
def options(text):
    if not isinstance(text, str) or len(text) > MAX_INSTRUCTIONS:
        raise ValueError('Use no máximo 2000 caracteres nas instruções.')
    text=''.join(c for c in unicodedata.normalize('NFKD',text.lower().strip()) if not unicodedata.combining(c))
    if text in ('','v14','edicao automatica'): return set(PRESETS['cinematografico'])
    result=set()
    for part in text.replace(';',',').split(','):
        part=part.strip()
        if not part: continue
        if part in PRESETS: result.update(PRESETS[part])
        elif part in ALIASES: result.add(ALIASES[part])
        else: raise ValueError('Comando desconhecido: '+part+'. Use: '+', '.join([*PRESETS,*ALIASES]))
    return result

def validate(text):
    result = options(text)
    if result & UNSUPPORTED:
        raise ValueError('Trilha sonora, efeitos sonoros, B-roll e tela dividida ainda não estão integrados. Use cinematografico, educativo, premium, zoom, motion graphics ou legendas por frases.')
    return result
