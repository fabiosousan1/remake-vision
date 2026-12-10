import unicodedata
import re

MAX_INSTRUCTIONS = 100000
UNSUPPORTED = {'trilha', 'sfx', 'broll', 'split'}

PRESETS = {'cinematografico': {'cinema','laranja','zoom','frases','audio','motion','transicoes'}, 'educativo': {'laranja','frases','audio','motion'}, 'premium': {'cinema','laranja','zoom','frases','audio','motion','transicoes'}}
ALIASES = {'cinema':'cinema','cor laranja':'laranja','laranja':'laranja','sem verde':'laranja','zoom':'zoom','legendas por frases':'frases','audio profissional':'audio','motion graphics':'motion','titulos animados':'motion','transicoes':'transicoes','trilha sonora':'trilha','efeitos sonoros':'sfx','b-roll':'broll','tela dividida':'split'}
def options(text):
    if not isinstance(text, str) or len(text) > MAX_INSTRUCTIONS:
        raise ValueError('Use no máximo 100.000 caracteres nas instruções.')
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


def prepare(text,engine='reference',reference_count=0):
    """Plano explícito para uma intenção reconhecida; não é interpretação livre por IA."""
    if engine not in ('basic','custom','reference','professional','remotion'):raise ValueError('Modo de edição inválido.')
    if not isinstance(reference_count,int) or isinstance(reference_count,bool) or not 0<=reference_count<=10:raise ValueError('Quantidade de referências inválida.')
    if not isinstance(text,str) or len(text)>MAX_INSTRUCTIONS:raise ValueError('Use no máximo 100.000 caracteres nas instruções.')
    folded=''.join(c for c in unicodedata.normalize('NFKD',text.lower()) if not unicodedata.combining(c))
    folded=' '.join(folded.split())
    research=bool(re.search(r'https?://|comando de analise magnetica|busca de referencias|\bbusque\b|\bpesquise\b',folded))
    if research:raise ValueError('Esse é um comando de pesquisa/análise de links. Use Captação de referências. Aqui selecione MP4s e comandos de edição, como premium, zoom e legendas por frases.')
    kind='commands';warnings=[];canonical=text
    try:opts=validate(text)
    except ValueError:
        intent=bool(re.search(r'\breferencias?\b',folded) and re.search(r'\b(analise|analisar|identifique|identificar)\b',folded))
        if not intent:raise
        if not reference_count:raise ValueError('Selecione pelo menos um MP4 de referência para analisar e editar. Links devem ser usados na aba Captação de referências.')
        if engine not in ('custom','reference','professional'):raise ValueError('Escolha Editar com referência ou Profissional em camadas para esse pedido.')
        unsupported=[word for word in ('trilha sonora','efeitos sonoros','b-roll','tela dividida','3d','clonar') if re.search(r'\b'+re.escape(word)+r'\b',folded) and not re.search(r'\b(?:sem|nao (?:use|aplique|adicione|gere|gerar))\s+'+re.escape(word),folded)]
        if unsupported:raise ValueError('O pedido inclui recursos sem integração automática: '+', '.join(unsupported)+'. Use os ajustes disponíveis ou gere o comando completo em Captação de referências.')
        if re.search(r'\bsem (?:o |as )?(?:legendas|audio)\b',folded):raise ValueError('Este modo preserva a fala e gera legendas. A remoção de áudio ou legendas não está integrada a esse plano.')
        engine='professional' if engine=='professional' else 'reference'
        preset=next((name for name in PRESETS if re.search(r'\b'+name+r'\b',folded)),'cinematografico')
        opts=set(PRESETS[preset]);opts.discard('laranja')
        if re.search(r'\bzoom\b',folded):opts.add('zoom')
        if re.search(r'\bsem zoom\b',folded):opts-={'zoom','cinema'}
        if re.search(r'\bsem (?:motion graphics|grafismos|titulos animados|animacoes)\b',folded):opts.discard('motion')
        if re.search(r'\bsem (?:transicoes|fade)\b',folded):opts.discard('transicoes')
        if re.search(r'\bsem (?:ajustar|normalizar|alterar) (?:o )?audio\b',folded):opts.discard('audio')
        if ('laranja' in folded and not re.search(r'\bsem (?:a cor )?laranja\b',folded)) or 'sem verde' in folded:opts.add('laranja')
        names={'cinema':'cinema','laranja':'laranja','zoom':'zoom','frases':'legendas por frases','audio':'audio profissional','motion':'motion graphics','transicoes':'transicoes'}
        canonical=', '.join(names[key] for key in sorted(opts))
        opts=validate(canonical);kind='reference_intent'
        warnings=['O pedido foi convertido no plano abaixo; o texto livre não é executado integralmente por IA.',
                  'A análise mede cor, ritmo visual e composição. Não reconstrói automaticamente todos os cortes, fontes ou efeitos da referência.']
    if engine in ('reference','professional') and not reference_count:raise ValueError('Selecione pelo menos um MP4 de referência.')
    if engine in ('basic','remotion') and text:raise ValueError('Os ajustes deste campo são usados nos modos personalizado e com referência.')
    if engine=='reference':
        applied=['Analisar os MP4s de referência: paleta, contraste, ritmo visual e composição','Legendas sincronizadas e fala original preservada']
        if opts&{'zoom','cinema'}:applied.append('Zoom suave com cadência adaptada')
        if 'motion' in opts:applied.append('Grafismos e legendas animados')
        if 'transicoes' in opts:applied.append('Entrada e saída suaves')
        if 'audio' in opts:applied.append('Ajuste do nível de áudio')
        warnings.append('Este modo mantém a duração e não copia os cortes do vídeo de referência.')
    elif engine=='professional':applied=['Modelo em duas janelas com bruto e edição sincronizados','Paleta e ciclo visual da referência','Legendas, fonte local e grafismos do modelo']
    else:applied=['Executar os comandos de edição disponíveis no modo selecionado']
    return {'engine':engine,'instructions':canonical,'request_type':kind,'applied':applied,'warnings':warnings,'original_text':text}
