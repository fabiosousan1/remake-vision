"""Adapta o REMAKER existente para a edição web com transcrição automática."""
from pathlib import Path
import json
import tempfile
from midia_n1 import validate_output, transcribe
from estilo_referencia_n1 import analyze_references
from instrucoes_n1 import prepare


def edit(video, references, output, instructions='', profile=None):
    source,target=validate_output(video,output)
    paths=[Path(path).resolve() for path in references]
    instructions=prepare(instructions,'reference',len(paths))['instructions']
    if not paths:raise ValueError('Selecione uma referência antes de editar.')
    if target in paths:raise ValueError('A saída não pode substituir uma referência.')
    from instrucoes_n1 import validate
    opts=validate(instructions)
    if 'camadas' in opts:
        from modelo_camadas_n1 import edit as render_layers
        return render_layers(source,paths,target,instructions=instructions,profile=profile,preview='previa' in opts)
    from modelo_infografico_n1 import matched_model, edit as render_infographic
    if matched_model(paths):
        print('Referência reconhecida: composição explicativa em camadas.', flush=True)
        return render_infographic(source, paths, target, instructions=instructions, profile=profile)
    from modelo_cards_n1 import matched_model as cards_model, edit as render_cards
    if cards_model(paths):
        print('Referência reconhecida: cartões claros/escuros com apresentador em janela e círculo.', flush=True)
        return render_cards(source, paths, target, instructions=instructions, profile=profile)
    style=profile if profile is not None else analyze_references(paths)
    print('Referências analisadas: '+str(len(style['referencias'])),flush=True)
    print('Transcrevendo o vídeo bruto...',flush=True)
    words=transcribe(source,'small')
    segments=[{'palavras':[{'inicio':start,'fim':end,'texto':text} for start,end,text in words]}]
    from remaker_pro_n1 import edit as render
    with tempfile.TemporaryDirectory(prefix='n1_referencia_') as temporary:
        transcript=Path(temporary)/'transcricao.json'
        transcript.write_text(json.dumps(segments,ensure_ascii=False),encoding='utf-8')
        render(source,paths[0],transcript,target,instructions=instructions,style=style)
    return {'output':str(target),'captions':bool(words),'references':len(paths),'profile':style}
