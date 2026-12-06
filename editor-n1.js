(() => {
  const start = $('edit-start'), result = $('edit-result'), remove = $('edit-delete');
  const status = text => $('edit-status').textContent = text;
  let known = false, busy = false, submitting = false, downloading = false;
  let checking = false, timer, output = null, dismissed = null;
  let revision = 0;
  let previewURL = null, previewKey = null, previewGeneration = 0, rawURL = null;

  function updateButtons() {
    start.disabled = !known || busy || submitting || downloading;
    result.disabled = remove.disabled = downloading || submitting || busy;
  }
  function clearPreview() {
    previewGeneration++;
    const video = $('edited-preview');
    video.pause(); video.removeAttribute('src'); video.load(); video.hidden = true;
    $('ready-placeholder').hidden = false;
    if (previewURL) URL.revokeObjectURL(previewURL);
    previewURL = previewKey = null;
  }
  function hideResult() {
    result.style.display = remove.style.display = 'none';
    clearPreview();
  }
  async function videoBlob() {
    const response = await fetch(BRIDGE_URL + '/edit-result', {cache: 'no-store'});
    if (!response.ok) throw Error('Vídeo indisponível: ' + response.status);
    const blob = await response.blob();
    if (!blob.size || !blob.type.startsWith('video/mp4')) throw Error('Resposta não contém um MP4 válido');
    return blob;
  }
  async function loadPreview(key) {
    if (previewKey === key) return;
    const generation = previewGeneration;
    try {
      const blob = await videoBlob();
      if (generation !== previewGeneration || key !== output || dismissed === key) return;
      clearPreview();
      previewURL = URL.createObjectURL(blob); previewKey = key;
      $('edited-preview').src = previewURL; $('edited-preview').hidden = false;
      $('ready-placeholder').hidden = true;
    } catch {
      if (generation === previewGeneration) $('ready-placeholder').textContent = 'Não foi possível carregar a prévia. Tentando novamente.';
    }
  }
  function schedule() {
    clearTimeout(timer);
    timer = setTimeout(check, 5000);
  }
  async function check() {
    if (checking || submitting || downloading) { schedule(); return; }
    checking = true;
    const currentRevision = revision;
    try {
      const state = await bridgeRequest('/edit-status');
      if (currentRevision !== revision || submitting || downloading) return;
      known = true; busy = Boolean(state.running);
      output = state.output ? String(state.output) : null;
      if (busy) {
        dismissed = null; hideResult();
        $('ready-placeholder').textContent = 'Edição em andamento...';
        status('Edição em andamento. Acompanhando automaticamente.');
      } else if (state.error) {
        hideResult(); $('ready-placeholder').textContent = 'Seu vídeo pronto aparecerá aqui.';
        status('Erro na edição: ' + state.error);
      } else if (state.finished && output) {
        if (dismissed === output) {
          hideResult(); $('ready-placeholder').textContent = 'Resultado removido da visualização.';
          status('Resultado ocultado. O arquivo continua salvo no computador.');
        } else {
          result.style.display = remove.style.display = 'inline-block';
          status('Vídeo pronto! Assista antes de baixar.');
          await loadPreview(output);
        }
      } else {
        hideResult(); $('ready-placeholder').textContent = 'Seu vídeo pronto aparecerá aqui.';
        status('Selecione um vídeo MP4 para iniciar.');
      }
    } catch {
      if (currentRevision !== revision || submitting || downloading) return;
      known = false; result.style.display = remove.style.display = 'none';
      status('Windows desconectado. Abra INICIAR_PONTE_N1.bat. A reconexão e a consulta do resultado são automáticas.');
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
  };
  const engine = $('edit-engine'), instructions = $('edit-instructions');
  function modeChanged() {
    instructions.disabled = engine.value !== 'custom';
    start.textContent = engine.value === 'custom' ? 'Executar instruções' : 'Iniciar edição automática';
    $('instructions-help').textContent = engine.value === 'custom'
      ? 'Separe os comandos por vírgulas. Sem instruções, será aplicado o estilo cinematográfico.'
      : 'As instruções salvas serão usadas ao selecionar Cinematográfico N1.';
  }
  engine.onchange = modeChanged; modeChanged();

  start.onclick = async () => {
    if (!known || busy || submitting || downloading) return;
    const file = $('edit-video').files[0];
    if (!file || !file.size) return status('Selecione um vídeo MP4 primeiro.');
    if (file.size > 250 * 1024 * 1024) return status('O vídeo deve ter até 250 MB.');
    if (!/\.mp4$/i.test(file.name)) return status('Selecione um arquivo com extensão .mp4.');
    const mode = engine.value;
    const text = mode === 'custom' ? instructions.value.trim() || 'cinematografico' : '';
    submitting = true; revision++; updateButtons();
    let uploadStarted = false;
    try {
      const capabilities = await bridgeRequest('/edit-capabilities');
      if (mode === 'custom' && capabilities.custom && capabilities.api_version !== 2) throw Error('Esta ponte é antiga. Feche a janela antiga e inicie INICIAR_PONTE_N1.bat da pasta remake-vision-oficial.');
      if (!capabilities[mode]) throw Error('Modo indisponível. ' +
        (capabilities.missing?.[mode]?.length ? 'Instale: ' + capabilities.missing[mode].join(', ') : 'Atualize a Ponte N1.'));
      status('Enviando vídeo para a Ponte Windows...');
      uploadStarted = true;
      const response = await fetch(BRIDGE_URL + (mode === 'custom' ? '/edit?engine=custom' : mode === 'remotion' ? '/edit?engine=remotion' : '/edit'), {
        method: 'POST', headers: {'Content-Type': 'video/mp4', ...(text ? {'X-Edit-Instructions': encodeURIComponent(text)} : {})}, body: file
      });
      const data = await response.json();
      if (!response.ok) { uploadStarted = false; throw Error(data.error || 'Falha no envio'); }
      busy = true; dismissed = null; hideResult();
      $('ready-placeholder').textContent = 'Edição em andamento...';
      status('Vídeo recebido. Acompanhando a edição automaticamente.');
    } catch (error) {
      status(uploadStarted
        ? 'Não foi possível confirmar o envio. Consultando a ponte automaticamente antes de permitir novo envio.'
        : 'Não foi possível iniciar: ' + error.message);
    } finally {
      submitting = false;
      // Uma resposta perdida pode esconder um trabalho que já começou na ponte.
      if (uploadStarted) known = false;
      updateButtons(); schedule();
    }
  };

  result.onclick = async () => {
    if (downloading || busy || submitting || !known) return;
    downloading = true; revision++; updateButtons();
    try {
      let handle;
      if (typeof window.showSaveFilePicker === 'function') {
        try {
          handle = await window.showSaveFilePicker({suggestedName: 'Remake_Vision_editado.mp4', types: [{description: 'Vídeo MP4', accept: {'video/mp4': ['.mp4']}}]});
        } catch (error) {
          if (error.name === 'AbortError') { status('Salvamento cancelado.'); return; }
          if (!['SecurityError', 'NotSupportedError'].includes(error.name)) throw error;
        }
      }
      status('Baixando vídeo editado...');
      const blob = await videoBlob();
      if (handle) {
        const writer = await handle.createWritable(); await writer.write(blob); await writer.close();
        status('Vídeo salvo na pasta escolhida.');
      } else {
        const url = URL.createObjectURL(blob), link = document.createElement('a');
        link.href = url; link.download = 'Remake_Vision_editado.mp4';
        document.body.appendChild(link); link.click(); link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 60000);
        status('Download solicitado. Confira a pasta Downloads.');
      }
    } catch (error) { status('Falha ao salvar: ' + error.message + '. Tente baixar novamente.'); }
    finally { downloading = false; updateButtons(); schedule(); }
  };
  remove.onclick = () => { if (!busy && !downloading && !submitting) $('delete-video-dialog').showModal(); };
  $('delete-video-yes').onclick = () => {
    $('delete-video-dialog').close();
    if (busy || downloading || submitting) return;
    dismissed = output; hideResult();
    $('ready-placeholder').textContent = 'Resultado removido da visualização.';
    status('Resultado ocultado. O arquivo continua salvo no computador.');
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
    if (!name || !text) { styleStatus.textContent = 'Preencha o nome e as instruções.'; return; }
    const next = styles.filter(item => item.name !== name).concat({name, instructions: text});
    try {
      localStorage.setItem(styleKey, JSON.stringify(next)); styles = next; renderStyles();
      styleStatus.textContent = 'Estilo salvo neste navegador.';
    } catch { styleStatus.textContent = 'Não foi possível salvar o estilo.'; }
  };
  $('edit-style-list').onchange = event => {
    if (event.target.value === '') return;
    const item = styles[Number(event.target.value)];
    if (!item) return;
    instructions.value = item.instructions; $('edit-style-name').value = item.name;
    engine.value = 'custom'; modeChanged();
    styleStatus.textContent = 'Estilo carregado. Você pode ajustar as instruções.';
  };
  window.addEventListener('focus', check);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) check(); });
  window.addEventListener('pagehide', () => { clearPreview(); if (rawURL) URL.revokeObjectURL(rawURL); rawURL = null; });
  window.addEventListener('pageshow', () => { $('edit-video').onchange(); check(); });
  updateButtons(); check();
})();
