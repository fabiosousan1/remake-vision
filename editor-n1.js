(() => {
  const start = $('edit-start'), result = $('edit-result'), remove = $('edit-delete');
  const status = text => $('edit-status').textContent = text;
  const bridgeFetch=(path,opts={})=>window.VisionBridge?.fetch?window.VisionBridge.fetch(path,opts):fetch(BRIDGE_URL+path,opts);
  let known = false, busy = false, submitting = false, downloading = false;
  let checking = false, timer, output = null, dismissed = null;
  let resultReady=false, resultKind='full';
  let sessionJob=null, pendingRecovery=null;
  const validFiles=(input,max)=>input.files.length>0&&input.files.length<=max&&Array.from(input.files).every(f=>f.size>0&&f.size<=250*1024*1024&&/\.mp4$/i.test(f.name));
  const safeError=value=> /[A-Za-z]:[\\/]|Traceback|subprocess|returned non-zero|python\.exe|\{\s*"/i.test(String(value))||String(value).length>450?'Não foi possível concluir esta etapa. Confira o arquivo e tente novamente.':String(value);
  const recovery=document.createElement('button');recovery.id='edit-recover';recovery.type='button';recovery.className='secondary';recovery.hidden=true;recovery.textContent='Abrir edição anterior';$('edit-status').after(recovery);
  const discardRecovery=document.createElement('button');discardRecovery.id='edit-recover-discard';discardRecovery.type='button';discardRecovery.className='secondary';discardRecovery.hidden=true;discardRecovery.textContent='Descartar recuperação';recovery.after(discardRecovery);
  let dismissedRecovery=null;try{dismissedRecovery=sessionStorage.getItem('n1-dismissed-recovery');}catch{}
  recovery.onclick=()=>{if(pendingRecovery){sessionJob=pendingRecovery;discardRecovery.hidden=true;draftDirty=false;check();}};
  discardRecovery.onclick=()=>{if(!pendingRecovery)return;if(!confirm('Descartar a recuperação nesta sessão? O arquivo editado continuará no computador e não será apagado.'))return;dismissedRecovery=String(pendingRecovery);try{sessionStorage.setItem('n1-dismissed-recovery',dismissedRecovery);}catch{}pendingRecovery=null;recovery.hidden=true;discardRecovery.hidden=true;hideResult();status('Recuperação descartada nesta sessão. O arquivo continua no computador.');updateButtons();};
  try { dismissed = sessionStorage.getItem('n1-dismissed-result'); } catch {}
  let revision = 0;
  let draftDirty=false, previousJob=null, awaitingNewJob=false, lastJob=null, localPlan=null, failureMessage='';
  function resetDraft(){
    if(busy||submitting||downloading)return;
    revision++; draftDirty=true; recovery.hidden=true;discardRecovery.hidden=true;pendingRecovery=null;previousJob=lastJob; localPlan=null; failureMessage='';
    hideResult(); batchSignature=''; $('edit-batch-results').replaceChildren(); $('edit-batch-results').hidden=true;
    $('edit-reference-analysis').hidden=true; $('edit-reference-analysis').textContent=''; clearPlan();
    $('ready-placeholder').textContent='Seu novo vídeo aparecerá aqui.'; status('Nova edição: confirme os arquivos e os ajustes.');
  }
  let previewURL = null, previewKey = null, previewGeneration = 0, rawURL = null;
  let selectedIndex = 0, batchJob = null, batchSignature = '', dismissKey = null;
  let resultQuery = '', resultName = 'Remake_Vision_editado.mp4';

  function updateButtons() {
    start.disabled = !known || busy || submitting || downloading || awaitingNewJob || Boolean(window.VisionMotion?.busy()) || !validFiles($('edit-video'),30) || (['reference','professional'].includes($('edit-engine').value)&&!validFiles($('edit-reference'),10));
    $('edit-video').disabled=$('edit-reference').disabled=busy||submitting||awaitingNewJob;
    $('edit-reference-clear').disabled=busy||submitting||awaitingNewJob||!$('edit-reference').files.length;
    if($('edit-clear-instructions'))$('edit-clear-instructions').disabled=busy||submitting||downloading||awaitingNewJob||!$('edit-instructions').value;
    for(const id of ['edit-music','edit-sfx'])if($(id))$(id).disabled=busy||submitting||awaitingNewJob||!['custom','reference','professional'].includes($('edit-engine').value);
    if($('edit-music-style'))$('edit-music-style').disabled=busy||submitting||awaitingNewJob||!$('edit-music')?.checked;
    for(const id of ['edit-caption-style','edit-motion-style'])$(id).disabled=busy||submitting||awaitingNewJob||engine.value!=='reference'||!$('edit-layers').checked;
    for(const id of ['edit-layers','edit-preview-short'])if($(id))$(id).disabled=busy||submitting||awaitingNewJob||engine.value!=='reference'||(id==='edit-preview-short'&&!$('edit-layers').checked);
    result.disabled = remove.disabled = downloading || submitting || busy || !known || !resultReady || draftDirty || awaitingNewJob;
    const select=document.querySelector('#edit-output-select');if(select)select.disabled=downloading||submitting||busy;
  }
  function clearPreview() {
    previewGeneration++;
    const video = $('edited-preview');
    video.pause(); video.removeAttribute('src'); video.load(); video.hidden = true;
    $('ready-placeholder').hidden = false;
    if (previewURL) URL.revokeObjectURL(previewURL);
    previewURL = previewKey = null;
    $('edit-comparison').hidden=true;$('edit-output-kind').hidden=true;
    const comparison=$('compare-reference');comparison.pause();comparison.removeAttribute('src');comparison.load();
  }
  function hideResult() {
    resultReady=false;
    result.disabled = remove.disabled = true;
    clearPreview();
  }
  async function videoBlob(query = '') {
    const response = await bridgeFetch('/edit-result' + query, {cache: 'no-store'});
    if (!response.ok) throw Error('Vídeo indisponível: ' + response.status);
    const blob = await response.blob();
    if (!blob.size || !blob.type.startsWith('video/mp4')) throw Error('Resposta não contém um MP4 válido');
    return blob;
  }
  async function loadPreview(key, query = '') {
    if (previewKey === key) return;
    const generation = previewGeneration;
    try {
      const blob = await videoBlob(query);
      if (generation !== previewGeneration || key !== output || dismissed === dismissKey) return;
      clearPreview();
      previewURL = URL.createObjectURL(blob); previewKey = key;
      $('edited-preview').src = previewURL; $('edited-preview').hidden = false;
      $('ready-placeholder').hidden = true;
      const reference=$('reference-preview');$('compare-reference-wrap').hidden=!reference.src;
      if(reference.src){$('compare-reference').src=reference.src;$('compare-reference').muted=false;}
      $('edit-comparison').hidden=false;
      $('edit-output-kind').hidden=false;$('edit-output-kind').textContent=resultKind==='preview'?'PRÉVIA · até 12 segundos · 540 × 960':'VÍDEO COMPLETO';
    } catch {
      if (generation === previewGeneration) $('ready-placeholder').textContent = 'Não foi possível carregar a prévia. Tentando novamente.';
    }
  }
  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(check, 5000);
  }
  function renderBatch(state) {
    const root = $('edit-batch-results'), items = Array.isArray(state.items) ? state.items : [];
    const signature = JSON.stringify([items, selectedIndex, busy, state.job_id]);
    if (signature !== batchSignature) {
      batchSignature = signature; root.replaceChildren(); root.hidden = !items.length;
      const ready=items.map((item,index)=>item.status==='completed'?index:-1).filter(index=>index>=0);
      if(ready.length>1){
        const label=document.createElement('label'),select=document.createElement('select');
        label.textContent='Vídeo para assistir, baixar ou remover';select.id='edit-output-select';select.setAttribute('aria-label','Escolher vídeo editado');
        ready.forEach(index=>select.append(new Option((index+1)+'. '+items[index].name,String(index))));
        select.value=String(selectedIndex);select.disabled=busy||downloading||submitting;
        select.onchange=()=>{selectedIndex=Number(select.value);dismissed=null;revision++;output=items[selectedIndex].output;resultQuery='?item='+selectedIndex;resultName='Remake_Vision_'+(selectedIndex+1)+'.mp4';clearPreview();check();};
        label.append(select);root.append(label);
      }
      items.forEach((item, index) => {
        const row = document.createElement('div'), name = document.createElement('strong'), detail = document.createElement('span');
        row.className = 'batch-result'; name.textContent = (index + 1) + '. ' + item.name;
        detail.textContent = ({queued:'Na fila',running:'Editando',completed:'Pronto',error:'Falhou'})[item.status] || item.status;
        row.append(name, detail);
        if (item.status === 'error') {const error=document.createElement('small');error.textContent=safeError(item.error);row.append(error);}
        if (item.status === 'completed') {

        }
        root.append(row);
      });
    }
    const plan=localPlan||state.instruction_plan;
    if(plan && Array.isArray(plan.applied) && Array.isArray(plan.warnings)){
      $('edit-plan-summary').hidden=false;
      $('edit-plan-summary').textContent='Plano registrado pela ponte (não é comprovação visual): '+plan.applied.join('; ')+'. '+plan.warnings.join(' ');
    }
    const profile = state.reference_profile;
    $('edit-reference-analysis').hidden = !profile;
    if(profile)$('edit-reference-analysis').textContent='Referência analisada. A edição usa uma direção autoral; confira o resultado antes de baixar.';
  }
  async function check() {
    if (checking || submitting || downloading) { schedule(); return; }
    checking = true;
    const currentRevision = revision;
    try {
      const state = await bridgeRequest('/edit-status');
      if (currentRevision !== revision || submitting || downloading) return;
      known = true; busy = Boolean(state.running);
      lastJob=state.job_id||state.output||null;
      if(!sessionJob && busy)sessionJob=lastJob;
      if(awaitingNewJob && lastJob!==previousJob && lastJob)sessionJob=lastJob;
      if(!busy && lastJob && dismissedRecovery===String(lastJob) && sessionJob!==lastJob && !awaitingNewJob){
        pendingRecovery=null;recovery.hidden=true;discardRecovery.hidden=true;hideResult();$('edit-batch-results').hidden=true;$('edit-reference-analysis').hidden=true;clearPlan();status('Recuperação descartada nesta sessão. O arquivo continua no computador. Selecione os arquivos para uma nova edição.');return;
      }
      if(!busy && lastJob && sessionJob!==lastJob && dismissedRecovery!==String(lastJob) && !draftDirty && !awaitingNewJob){
        pendingRecovery=lastJob;recovery.hidden=false;discardRecovery.hidden=false;hideResult();$('edit-batch-results').hidden=true;$('edit-reference-analysis').hidden=true;clearPlan();status('Comece uma nova edição. Há um resultado anterior disponível para recuperar.');return;
      }
      recovery.hidden=true;discardRecovery.hidden=true;
      if(awaitingNewJob && lastJob!==previousJob && lastJob){awaitingNewJob=false;draftDirty=false;failureMessage='';}
      if(draftDirty || awaitingNewJob){
        hideResult(); $('edit-batch-results').hidden=true; $('edit-reference-analysis').hidden=true;
        if(localPlan)showPlan(localPlan); else clearPlan();
        status(failureMessage || (awaitingNewJob?'Aguardando confirmação de um novo trabalho pela ponte.':'Nova edição: confirme os arquivos e os ajustes.')); return;
      }
      output = state.output ? String(state.output) : null;
      const items = Array.isArray(state.items) ? state.items : [];
      const ready = items.map((item,index)=>item.status==='completed'?index:-1).filter(index=>index>=0);
      if (batchJob !== state.job_id) {batchJob=state.job_id;selectedIndex=ready[0]||0;}
      if (ready.length && !ready.includes(selectedIndex)) selectedIndex=ready[0];
      resultQuery = items.length ? '?item='+selectedIndex : '';
      resultName = items.length ? 'Remake_Vision_'+(selectedIndex+1)+'.mp4' : 'Remake_Vision_editado.mp4';
      if (items.length && ready.length) output=items[selectedIndex].output;
      resultKind=items[selectedIndex]?.scene_plan?.output_kind||'full';
      if(resultKind==='preview')resultName='VISION_previa_12s.mp4';
      dismissKey=items.length?'batch:'+state.job_id:output;
      if(!busy && dismissed && dismissed===dismissKey){hideResult(); $('edit-batch-results').hidden=true; $('edit-reference-analysis').hidden=true; clearPlan(); status('Resultado ocultado. Os arquivos permanecem no computador.');return;}
      renderBatch(state);
      if (busy) {
        dismissed = null; hideResult();
        $('ready-placeholder').textContent = 'Edição em andamento...';
        status(state.progress?.label?state.progress.label+(Number.isFinite(state.progress.percent)?' · '+Math.round(state.progress.percent)+'%':''):state.stage==='analisando_referencias'?'Analisando os vídeos de referência...':
          items.length?'Editando vídeo '+state.current+' de '+state.total+'. Concluídos: '+state.completed+'.':'Edição em andamento. Acompanhando automaticamente.');
      } else if (items.length && ready.length) {
        if (dismissed === dismissKey) {hideResult();$('edit-batch-results').hidden=true;status('Resultados ocultados. Os arquivos continuam salvos no computador.');}
        else {
          resultReady=true;
          status((resultKind==='preview'?'Prévia concluída. Para gerar o vídeo completo, desmarque a prévia e execute novamente. ':'Renderização concluída: ')+ready.length+' de '+items.length+' MP4 gerados. Revise a fidelidade visual antes de aprovar.'+(ready.length<items.length?' Confira os erros individuais abaixo.':''));
          await loadPreview(output,resultQuery);
        }
      } else if (state.error) {
        hideResult(); $('ready-placeholder').textContent = 'Seu vídeo pronto aparecerá aqui.';
        status('Erro na edição: ' + safeError(state.error));
      } else if (state.finished && output) {
        if (dismissed === dismissKey) {
          hideResult(); $('ready-placeholder').textContent = 'Resultado removido da visualização.';
          status('Resultado ocultado. O arquivo continua salvo no computador.');
        } else {
          resultReady=true;
          status('Vídeo pronto! Assista antes de baixar.');
          await loadPreview(output);
        }
      } else {
        hideResult(); $('ready-placeholder').textContent = 'Seu vídeo pronto aparecerá aqui.';
        status('Selecione um vídeo MP4 para iniciar.');
      }
    } catch (error) {
      if (currentRevision !== revision || submitting || downloading) return;
      known = false; resultReady=false;
      status(error?.pairingRequired?'Ponte encontrada, aguardando pareamento. Informe em Conexões o código exibido na janela da ponte no Windows.':'Ponte não encontrada. Abra a ponte no Windows e confirme o pareamento em Conexões. No celular, esta página não processa vídeos.');
    } finally {
      checking = false; updateButtons(); schedule();
    }
  }

  $('edit-video').onchange = () => {
    const video = $('raw-preview'), file = $('edit-video').files[0];
    video.pause(); video.removeAttribute('src'); video.load(); video.hidden = true;
    if (rawURL) URL.revokeObjectURL(rawURL);
    rawURL = null;
    if (file) { rawURL = URL.createObjectURL(file); video.src = rawURL; video.hidden = false; }
    $('edit-video-count').textContent = $('edit-video').files.length ? $('edit-video').files.length+' vídeo(s) selecionado(s). A prévia mostra o primeiro.' : '';
  };
  const engine = $('edit-engine'), instructions = $('edit-instructions');
  function clearPlan(){ $('edit-plan-summary').hidden=true; }
  instructions.oninput=()=>{resetDraft();updateButtons();};
  if($('edit-clear-instructions'))$('edit-clear-instructions').onclick=()=>{
    if(busy||submitting||downloading||awaitingNewJob)return;
    instructions.value='';
    if($('edit-style-list'))$('edit-style-list').value='';
    instructions.dispatchEvent(new Event('input',{bubbles:true}));
    instructions.focus();
    status('Instruções limpas. Escreva um novo comando ou execute sem instruções.');
  };
  function audioSettings(){const supported=['custom','reference','professional'].includes($('edit-engine').value);return {music:supported&&Boolean($('edit-music')?.checked),sfx:supported&&Boolean($('edit-sfx')?.checked),style:$('edit-music-style')?.value||'suave'};}
  function updateStyleDemo(){
    const demo=$('edit-style-demo'),caption=$('edit-caption-style').value,motion=$('edit-motion-style').value;
    demo.dataset.caption=caption;demo.dataset.motion=motion;
    const span=document.createElement('span');
    if(caption==='pop')span.textContent='Conteúdo';
    else if(caption==='discreta')span.textContent='Seu conteúdo em destaque';
    else {span.append('Seu ');const emphasis=document.createElement('em');emphasis.textContent='conteúdo';span.append(emphasis,' em destaque');}
    demo.replaceChildren(span);
    $('edit-style-description').textContent=({destaque:'Frases curtas com a palavra falada em destaque.',pop:'Uma palavra por vez, com entrada em escala.',caixa:'Frase sobre fundo escuro para aumentar o contraste.',discreta:'Texto menor, sem destaque individual.'})[caption]+' Use a prévia para conferir no seu vídeo.';
  }
  for(const id of ['edit-caption-style','edit-motion-style'])$(id).onchange=()=>{resetDraft();updateStyleDemo();updateButtons();};
  updateStyleDemo();
  for(const id of ['edit-layers','edit-preview-short'])$(id).onchange=()=>{if(!$('edit-layers').checked)$('edit-preview-short').checked=false;resetDraft();updateButtons();};
  for(const id of ['edit-music','edit-sfx','edit-music-style'])if($(id))$(id).onchange=()=>{resetDraft();updateButtons();};
  $('edit-video').addEventListener('change',()=>{resetDraft();updateButtons();});
  function showPlan(plan){
    const summary=$('edit-plan-summary');summary.hidden=false;
    summary.textContent='Plano de edição: '+plan.applied.join('; ')+'. '+plan.warnings.join(' ');
    if(plan.request_type==='reference_intent'&&engine.value!=='vision'){
      engine.value=plan.engine;modeChanged();
    }
  }
  function modeChanged() {
    instructions.disabled = !['custom','reference','professional'].includes(engine.value);
    start.textContent = 'Executar instruções';
    $('instructions-help').textContent = engine.value === 'professional'
      ? 'Modelo de comparação com bruto e edição sincronizados. Fonte e gráficos locais; paleta e ciclo adaptados à referência. Sem instruções, inclui zoom e grafismos.' : engine.value === 'reference'
      ? 'As referências definem paleta, ritmo visual, zoom e composição. Um pedido para analisar os MP4s será convertido em um plano de ajustes suportados. Comandos de pesquisa de links pertencem à aba Captação.' : engine.value === 'custom'
      ? 'Separe os comandos por vírgulas. Sem instruções, será aplicado o estilo cinematográfico.'
      : 'As instruções salvas serão usadas ao selecionar Cinematográfico N1.';
    $('edit-mode-description').textContent=engine.value==='professional'
      ? 'Duas janelas, grade, brilho, legendas e grafismos animados. Mantém a duração e uma única faixa de voz. A renderização é mais demorada.' : engine.value==='reference'
      ? 'Adapta as referências a cada vídeo e preserva a fala original. Um MP4 separado por entrada.'
      : engine.value==='remotion'?'Títulos, movimentos e legendas na composição Remotion.':'Cortes de silêncio e legendas sincronizadas.';
  }
  engine.onchange = ()=>{clearPlan();modeChanged();updateButtons();}; modeChanged();
  $('edit-command-to-analysis').onclick=()=>{
    const text=instructions.value.trim();if(!text)return status('Escreva ou cole primeiro o comando de análise.');
    if(window.N1Capture?.useText)window.N1Capture.useText(text);
    else status('Abra Captação de referências para pesquisar e analisar links. Para editar, use premium, zoom e legendas por frases.');
  };
  function referenceChanged() {
    clearPlan();
    const files=$('edit-reference').files;
    if(engine.value==='vision'){
      // O preset VISION é o padrão e não pode ser trocado ao selecionar ou limpar referência.
    }else if (files.length && engine.value!=='professional') engine.value='reference';
    else if (!files.length && ['reference','professional'].includes(engine.value)) engine.value='custom';
    $('edit-reference-count').textContent=files.length?files.length+' referência(s) selecionada(s).':'';
    modeChanged();
  }
  window.addEventListener('n1-reference-change',()=>{referenceChanged();resetDraft();updateButtons();});
  referenceChanged();

  start.onclick = async () => {
    if (!known || busy || submitting || downloading) return;
    const file = $('edit-video').files[0];
    if (!file || !file.size) return status('Selecione um vídeo MP4 primeiro.');
    if (file.size > 250 * 1024 * 1024) return status('O vídeo deve ter até 250 MB.');
    if (!/\.mp4$/i.test(file.name)) return status('Selecione um arquivo com extensão .mp4.');
    let mode = engine.value;
    const videos=Array.from($('edit-video').files), references=Array.from($('edit-reference').files);
    if (videos.length>30 || references.length>10) return status('Selecione até 30 vídeos e 10 referências por lote.');
    if ([...videos,...references].some(item=>!item.size||item.size>250*1024*1024||!/\.mp4$/i.test(item.name))) return status('Cada arquivo deve ser um MP4 de até 250 MB.');
    if (['reference','professional'].includes(mode)&&!references.length) return status('Selecione pelo menos um vídeo de referência.');
    let text = mode === 'custom' ? instructions.value.trim() || 'cinematografico' : ['reference','professional'].includes(mode) ? instructions.value.trim() : '';
    const uploaded=[];
    resetDraft(); submitting = true; revision++; updateButtons();
    let uploadStarted = false;
    try {
      const capabilities = await bridgeRequest('/edit-capabilities');
      if(window.VisionMotion?.busy())throw Error('Aguarde a transcrição terminar.');
      const motion=mode==='vision'?window.VisionMotion?.config():undefined;
      const audio=audioSettings();
      const layers=$('edit-layers').checked,shortPreview=$('edit-preview-short').checked;
      const visual=layers?{caption:$('edit-caption-style').value,motion:$('edit-motion-style').value}:undefined;
      if(visual&&!capabilities.visual_styles?.version)throw Error('Atualize a Ponte N1 para usar os estilos de legenda e movimento.');
      if(layers&&!capabilities.advanced_layers?.available)throw Error('Atualize a Ponte N1 para usar o recorte avançado.');
      if(shortPreview&&!capabilities.short_preview)throw Error('Atualize a Ponte N1 para gerar a prévia curta.');
      if(layers)text=[text||'cinematografico','camadas avancadas',...(shortPreview?['previa de 12 segundos']:[])].join(', ');
      let referenceHash;
      if(layers&&references.length===1)referenceHash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await references[0].arrayBuffer())),b=>b.toString(16).padStart(2,'0')).join('');
      if((audio.music||audio.sfx)&&!capabilities.audio_mixing)throw Error('Atualize a Ponte N1 para usar música e efeitos sonoros.');
      if(mode==='reference'&&!capabilities.instruction_plan)throw Error('Atualize a Ponte N1: a validação do prompt é obrigatória.');
      if(capabilities.instruction_plan&&['custom','reference','professional','vision'].includes(mode)){
        status('Preparando o plano de edição antes de enviar os arquivos...');
        let plan;
        try { plan=await bridgeRequest('/edit-plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({instructions:text,engine:mode,reference_count:references.length,reference_sha256:referenceHash,audio,visual,motion})}); }
        catch(error){
          if(mode!=='reference'||!/recursos sem integração automática/i.test(error.message))throw error;
          const original=text;
          const omitted=[];
          text=text.replace(/b-roll|tela dividida|\b3d\b|\bclonar\b/gi,word=>{omitted.push(word);return 'recurso indisponível';});
          plan=await bridgeRequest('/edit-plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({instructions:text,engine:mode,reference_count:references.length,reference_sha256:referenceHash,audio,visual,motion})});
          plan.original_text=original;plan.warnings=[...(plan.warnings||[]),'Não executados: '+[...new Set(omitted)].join(', ')+'. A ponte recebeu uma versão compatível do pedido.'];
        }
        localPlan=plan;showPlan(plan);mode=plan.engine;text=plan.instructions;
      }
      if(references.length&&!['reference','professional','vision'].includes(mode))throw Error('Escolha Editar com referência ou Profissional em camadas, ou limpe as referências para usar outro modo.');
      const useBatch=['reference','professional','vision'].includes(mode)||videos.length>1;
      if (mode === 'custom' && capabilities.custom && capabilities.api_version !== 2) throw Error('Esta ponte é antiga. Feche a janela antiga e inicie INICIAR_PONTE_N1.bat da pasta remake-vision-oficial.');
      if (!capabilities[mode]) throw Error('Modo indisponível. ' +
        (capabilities.missing?.[mode]?.length ? 'Instale: ' + capabilities.missing[mode].join(', ') : 'Atualize a Ponte N1.'));
      if (useBatch && !capabilities.batch) throw Error('Atualize a Ponte N1 para editar com referências e em lote.');
      let response;
      if (useBatch) {
        const ids={video:[],reference:[]};
        for (const [role,files] of [['reference',references],['video',videos]]) {
          for (let index=0;index<files.length;index++) {
            status('Enviando '+(role==='reference'?'referência ':'vídeo ')+(index+1)+' de '+files.length+'...');
            const prepared=role==='video'&&mode==='vision'?window.VisionMotion?.uploadFor(files[index]):null;
            if(prepared){ids[role].push(prepared);uploaded.push(prepared);continue;}
            const upload=await bridgeFetch('/edit-assets?role='+role,{method:'POST',headers:{'Content-Type':'video/mp4','X-Video-Name':encodeURIComponent(files[index].name)},body:files[index]});
            const asset=await upload.json();
            if(!upload.ok||!asset.id)throw Error(asset.error||'Falha ao enviar arquivo.');
            ids[role].push(asset.id);uploaded.push(asset.id);
          }
        }
        uploadStarted=true; awaitingNewJob=true;
        response=await bridgeFetch('/edit-batch',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({videos:ids.video,references:ids.reference,engine:mode,instructions:text,audio,visual,motion})});
      } else {
      status('Enviando vídeo para a Ponte Windows...');
      uploadStarted = true;
      response = await bridgeFetch(mode === 'custom' ? '/edit?engine=custom' : mode === 'remotion' ? '/edit?engine=remotion' : '/edit', {
        method: 'POST', headers: {'Content-Type': 'video/mp4', ...(text ? {'X-Edit-Instructions': encodeURIComponent(text)} : {})}, body: file
      });
      }
      const data = await response.json();
      if (!response.ok) { uploadStarted = false; awaitingNewJob=false; throw Error(data.error || 'Falha no envio'); }
      window.VisionMotion?.consumed();
      busy = true; dismissed = null; try { sessionStorage.removeItem('n1-dismissed-result'); } catch {} hideResult();
      $('ready-placeholder').textContent = 'Edição em andamento...';
      status('Vídeo recebido. Acompanhando a edição automaticamente.');
    } catch (error) {
      failureMessage=uploadStarted?'Não foi possível confirmar o envio. Consultando a ponte automaticamente.':'Não foi possível iniciar: '+safeError(error.message);
      status(failureMessage);
    } finally {
      if (!uploadStarted && uploaded.length) {
        try {await bridgeFetch('/edit-assets/discard',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids:uploaded})});} catch {}
      }
      submitting = false;
      // Uma resposta perdida pode esconder um trabalho que já começou na ponte.
      if (uploadStarted) known = false;
      updateButtons(); schedule();
    }
  };

  async function downloadResult(query='',filename='Remake_Vision_editado.mp4') {
    if (downloading || busy || submitting || !known || draftDirty || awaitingNewJob || !resultReady) return;
    downloading = true; revision++; updateButtons();
    try {
      // Downloads usam o fluxo padrão do navegador, inclusive no cliente embutido.
      let handle;
      status('Baixando vídeo editado...');
      const exportKind=$('vision-export')?.value||'mp4';
      let blob;
      if(exportKind==='mp4')blob=await videoBlob(query);
      else {const response=await bridgeFetch('/edit-artifact?kind='+exportKind+(query?'&'+query.slice(1):''));if(!response.ok){const data=await response.json();throw Error(data.error||'Formato indisponível.');}blob=await response.blob();}
      if (handle) {
        const writer = await handle.createWritable(); await writer.write(blob); await writer.close();
        status('Vídeo salvo na pasta escolhida.');
      } else {
        const url = URL.createObjectURL(blob), link = document.createElement('a');
        link.href = url; link.download = filename;
        document.body.appendChild(link); link.click(); link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 60000);
        status('Download solicitado. Confira a pasta Downloads.');
      }
    } catch (error) { status('Falha ao salvar: ' + safeError(error.message) + '. Tente baixar novamente.'); }
    finally { downloading = false; updateButtons(); schedule(); }
  }
  result.onclick=()=>{const kind=$('vision-export')?.value||'mp4';return downloadResult(resultQuery,kind==='cover'?'VISION_capa.jpg':kind==='srt'?'VISION_legendas.srt':resultName.replace('Remake_Vision','VISION'));};
  remove.onclick = async () => {
    if (busy || downloading || submitting || !known || !output || !lastJob || draftDirty || awaitingNewJob || !resultReady) return;
    const target=output, job=lastJob, item=resultQuery?selectedIndex:null;
    revision++;submitting=true;updateButtons();let removed=false;
    try {
      const capabilities=await bridgeRequest('/edit-capabilities');
      if(!capabilities.delete_result)throw Error('Atualize a Ponte N1 no Windows para remover o arquivo editado.');
      const response=await bridgeFetch('/edit-delete',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job_id:job,item,output:target})});
      const data=await response.json();
      if(!response.ok||!data.deleted)throw Error(data.error||'Remoção não confirmada');
      dismissed=null;try{sessionStorage.removeItem('n1-dismissed-result');}catch{}
      hideResult();output=null;batchSignature='';draftDirty=false;localPlan=null;failureMessage='';removed=true;
    }catch(error){status('Não foi possível remover: '+safeError(error.message));}
    finally{
      submitting=false;updateButtons();
      if(removed){await check();if(!output){$('ready-placeholder').textContent='Vídeo editado removido. Original preservado.';status('Vídeo editado removido sem salvar.');}}
      schedule();
    }
  };

  const styleKey = 'n1-edit-styles-v1', styleStatus = $('edit-style-status');
  let styles = [];
  try {
    const saved = JSON.parse(localStorage.getItem(styleKey) || '[]');
    if (Array.isArray(saved)) styles = saved.filter(item => item && typeof item.name === 'string' && typeof item.instructions === 'string');
  } catch { styleStatus.textContent = 'Não foi possível ler os estilos salvos.'; }
  function renderStyles() {
    const list = $('edit-style-list'); list.replaceChildren(new Option('Selecione um estilo', ''));
    styles.forEach((item, index) => list.add(new Option(item.name, String(index))));
  }
  renderStyles();
  $('edit-style-save').onclick = () => {
    const name = $('edit-style-name').value.trim(), text = instructions.value.trim();
    if (!name || (!text&&!$('edit-layers').checked)) { styleStatus.textContent = !name?'Dê um nome ao estilo.':'Preencha as instruções ou ative Camadas avançadas para salvar os ajustes visuais.'; return; }
    const next = styles.filter(item => item.name !== name).concat({name, instructions: text,visual:$('edit-layers').checked?{caption:$('edit-caption-style').value,motion:$('edit-motion-style').value}:null});
    try {
      localStorage.setItem(styleKey, JSON.stringify(next)); styles = next; renderStyles();
      styleStatus.textContent = 'Estilo salvo neste navegador.';
    } catch { styleStatus.textContent = 'Não foi possível salvar o estilo.'; }
  };
  $('edit-style-list').onchange = event => {
    if (event.target.value === '') return;
    const item = styles[Number(event.target.value)];
    if (!item) return;
    if(item.visual&&['destaque','pop','caixa','discreta'].includes(item.visual.caption)&&['referencia','suave','dinamico','nenhum'].includes(item.visual.motion)){$('edit-layers').checked=true;$('edit-caption-style').value=item.visual.caption;$('edit-motion-style').value=item.visual.motion;updateStyleDemo();updateButtons();}
    instructions.value = item.instructions; $('edit-style-name').value = item.name;
    instructions.dispatchEvent(new Event('input',{bubbles:true}));
    if(engine.value!=='vision')engine.value = $('edit-reference').files.length ? (engine.value==='professional'?'professional':'reference') : 'custom'; modeChanged();
    styleStatus.textContent = 'Estilo carregado. Você pode ajustar as instruções.';
  };
  window.addEventListener('vision-busy',updateButtons);
  window.addEventListener('focus', check);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) check(); });
  window.addEventListener('pagehide', () => { clearPreview(); if (rawURL) URL.revokeObjectURL(rawURL); rawURL = null; });
  window.addEventListener('pageshow', () => { $('edit-video').onchange(); check(); });
  updateButtons(); check();
})();
