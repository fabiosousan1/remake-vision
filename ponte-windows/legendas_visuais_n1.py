"""Legendas ASS reutilizáveis; texto e tempos pertencem à fala do próprio bruto."""
from modelo_infografico_n1 import stamp,color,safe

BOX_STYLE='Style: CaptionBox,Arial,56,&H00FFFFFF,&H00FFFFFF,&H00121812,&H00121812,-1,0,0,0,100,100,0,0,3,14,0,2,50,50,50,1\n'


def groups_for(plan):
    groups=[];current=[];scene_index=0;current_scene=0
    for word in plan['words']:
        while scene_index+1<len(plan['scenes']) and word['start']>=plan['scenes'][scene_index]['end']:scene_index+=1
        scene=plan['scenes'][scene_index]
        separated=current and (current_scene!=scene_index or word['start']-current[-1]['end']>.4)
        if current and (len(current)>=4 or len(' '.join(w['text'] for w in current+[word]))>30 or separated):groups.append(current);current=[]
        current.append(word)
        current_scene=scene_index
        if word['text'].endswith(('.','?','!')):groups.append(current);current=[]
    if current:groups.append(current)
    return groups


def caption_events(plan):
    config=plan['visual'];style=config['caption'];p=plan['palette'];out=[]
    words=plan['words'];group_for={id(w):g for g in groups_for(plan) for w in g}
    def event(start,end,text,style_name='Default'):
        if end>start:out.append(f'Dialogue: 8,{stamp(start)},{stamp(end)},{style_name},,0,0,0,,{text}')
    if style=='discreta':
        for group in groups_for(plan):
            scene=next(s for s in plan['scenes'] if s['start']<=group[0]['start']<s['end'])
            on_video=scene['layout'].startswith('card') or scene['layout']=='full'
            rgb='FFFFFF' if on_video or 'dark' in scene['layout'] else p['ink']
            motion=r'\fad(60,60)' if config['motion_enabled'] else ''
            tags=r'{\an2\pos(540,1660)\fs44\shad0'+(r'\bord1\3c&H121812&' if on_video else r'\bord0')+f'\\c&H{color(rgb)}&'+motion+'}'
            event(group[0]['start'],min(group[-1]['end']+.045,scene['end']),tags+' '.join(safe(w['text']) for w in group))
        return '\n'.join(out)+'\n'
    for i,word in enumerate(words):
        group=group_for[id(word)];scene=next(s for s in plan['scenes'] if s['start']<=word['start']<s['end'])
        end=min(word['end']+.045,words[i+1]['start'] if i+1<len(words) else plan['duration'],scene['end'])
        on_video=scene['layout'].startswith('card') or scene['layout']=='full'
        base='FFFFFF' if on_video or 'dark' in scene['layout'] or style=='caixa' else p['ink']
        if style=='pop':
            tags=r'{\an2\pos(540,1660)\fs82\shad0'+(r'\bord2\3c&H121812&' if on_video else r'\bord0')+f'\\c&H{color(p["accent"])}&'
            if config['motion_enabled']:
                tags+=r'\fscx80\fscy80\t(0,100,\fscx112\fscy112)\t(100,180,\fscx100\fscy100)'
            event(word['start'],end,tags+'}'+safe(word['text']));continue
        tags=r'{\an2\pos(540,1660)\fs56\shad0'+(r'\bord14' if style=='caixa' else r'\bord2\3c&H121812&' if on_video else r'\bord0')+'}'
        chunks=['{\\c&H'+color(p['accent'] if w is word else base)+'&}'+safe(w['text']) for w in group]
        event(word['start'],end,tags+' '.join(chunks),'CaptionBox' if style=='caixa' else 'Default')
    return '\n'.join(out)+'\n'
