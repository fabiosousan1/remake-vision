const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

function setup({state = {}, capabilities, post, storage} = {}) {
  const elements = new Map(), timers = new Map(), requests = [], events = {};
  const element = id => {
    if (!elements.has(id)) elements.set(id, {
      value: '', files: [], style: {}, hidden: true, disabled: false, textContent: '',
      pause() {}, load() {}, removeAttribute(name) { delete this[name]; },
      replaceChildren() {}, add() {}, showModal() { this.open = true; }, close() { this.open = false; }
    });
    return elements.get(id);
  };
  element('edit-engine').value = 'custom';
  const data = new Map(Object.entries(storage || {}));
  const context = {
    $: element, BRIDGE_URL: 'http://bridge', console, Option: function() {},
    localStorage: {getItem: key => data.get(key), setItem: (key, value) => data.set(key, value)},
    document: {addEventListener() {}, hidden: false, body: {appendChild() {}}, createElement: () => ({click() {}, remove() {}})},
    window: {addEventListener: (name, fn) => events[name] = fn},
    URL: {createObjectURL: () => 'blob:preview', revokeObjectURL() {}},
    setTimeout: (fn, delay) => { const key = Symbol(); timers.set(key, {fn, delay}); return key; },
    clearTimeout: key => timers.delete(key),
    bridgeRequest: async route => route === '/edit-status' ? {...state} : capabilities || {api_version: 2, custom: true, basic: true, remotion: true},
    fetch: async (url, options) => {
      requests.push({url, options});
      if (options?.method === 'POST') return post ? post() : {ok: true, json: async () => ({ok: true})};
      return {ok: true, blob: async () => ({size: 8, type: 'video/mp4'})};
    }
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', 'editor-n1.js'), 'utf8'), context);
  const flush = async () => { for (let i = 0; i < 12; i++) await Promise.resolve(); };
  const poll = async () => {
    const entry = [...timers].find(([, value]) => value.delay === 5000);
    assert.ok(entry, 'consulta deve continuar agendada'); timers.delete(entry[0]);
    await entry[1].fn(); await flush();
  };
  return {element, state, requests, flush, poll, context, events, data};
}

test('interface contém os elementos usados pelo controle de edição', () => {
  const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
  const script = fs.readFileSync(path.join(__dirname, '..', 'editor-n1.js'), 'utf8');
  const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(match => match[1]);
  assert.equal(new Set(ids).size, ids.length, 'IDs devem ser únicos');
  for (const match of script.matchAll(/\$\('([^']+)'\)/g)) assert.ok(ids.includes(match[1]), match[1]);
  assert.match(html, /<script src="editor-n1.js" defer><\/script>/);
});

test('recupera um resultado existente ao abrir e mantém oculto após remover', async () => {
  const app = setup({state: {finished: true, output: 'resultado.mp4'}}); await app.flush();
  assert.equal(app.element('edited-preview').hidden, false);
  assert.equal(app.element('edit-result').style.display, 'inline-block');
  app.element('edit-delete').onclick(); assert.equal(app.element('delete-video-dialog').open, true);
  app.element('edit-video'); app.element('delete-video-yes').onclick();
  await app.poll();
  assert.equal(app.element('edited-preview').hidden, true);
  assert.equal(app.element('edit-result').style.display, 'none');
  assert.equal(app.requests.filter(request => request.options?.method === 'POST').length, 0);
});

test('bloqueia reenvio durante edição e recupera o resultado', async () => {
  const app = setup({state: {running: true}}); await app.flush();
  assert.equal(app.element('edit-start').disabled, true);
  await app.element('edit-start').onclick(); assert.equal(app.requests.length, 0);
  Object.assign(app.state, {running: false, finished: true, output: 'novo.mp4'});
  await app.poll(); assert.equal(app.element('edit-start').disabled, false);
  assert.equal(app.element('edited-preview').hidden, false);
});

test('reconecta automaticamente após falha temporária de consulta', async () => {
  const app = setup(); await app.flush();
  const original = app.context.bridgeRequest;
  app.context.bridgeRequest = async () => { throw Error('offline'); };
  await app.poll(); assert.equal(app.element('edit-start').disabled, true);
  app.context.bridgeRequest = original;
  await app.poll(); assert.equal(app.element('edit-start').disabled, false);
});

test('envia instruções codificadas ao motor personalizado', async () => {
  const app = setup(); await app.flush();
  app.element('edit-video').files = [{name: 'video.mp4', size: 100}];
  app.element('edit-instructions').value = 'cinematográfico, zoom';
  await app.element('edit-start').onclick();
  const upload = app.requests.find(request => request.options?.method === 'POST');
  assert.match(upload.url, /engine=custom$/);
  assert.equal(decodeURIComponent(upload.options.headers['X-Edit-Instructions']), 'cinematográfico, zoom');
  assert.equal(app.element('edit-start').disabled, true);
});

test('modo básico mantém sua rota mesmo com instruções preenchidas', async () => {
  const app = setup(); await app.flush();
  app.element('edit-engine').value = 'basic'; app.element('edit-engine').onchange();
  app.element('edit-video').files = [{name: 'video.mp4', size: 100}];
  app.element('edit-instructions').value = 'premium';
  await app.element('edit-start').onclick();
  const upload = app.requests.find(request => request.options?.method === 'POST');
  assert.equal(upload.url, 'http://bridge/edit');
  assert.equal(upload.options.headers['X-Edit-Instructions'], undefined);
  assert.equal(app.element('edit-instructions').disabled, true);
});

test('não envia arquivo quando faltam dependências', async () => {
  const app = setup({capabilities: {custom: false, missing: {custom: ['fonttools']}}}); await app.flush();
  app.element('edit-video').files = [{name: 'video.mp4', size: 100}];
  await app.element('edit-start').onclick();
  assert.equal(app.requests.length, 0); assert.match(app.element('edit-status').textContent, /fonttools/);
});

test('ponte antiga não recebe instruções do editor atualizado', async () => {
  const app=setup({capabilities:{custom:true,basic:true,remotion:true}});await app.flush();
  app.element('edit-video').files=[{name:'video.mp4',size:100}];
  await app.element('edit-start').onclick();
  assert.equal(app.requests.length,0);
  assert.match(app.element('edit-status').textContent,/ponte é antiga/);
});

test('resposta perdida do upload exige consulta antes de liberar novo envio', async () => {
  const app = setup({post: async () => { throw Error('conexão perdida'); }}); await app.flush();
  app.element('edit-video').files = [{name: 'video.mp4', size: 100}];
  await app.element('edit-start').onclick(); assert.equal(app.element('edit-start').disabled, true);
  app.state.running = true; await app.poll(); assert.equal(app.element('edit-start').disabled, true);
});

test('consulta antiga não libera reenvio após um upload novo', async () => {
  const app = setup(); await app.flush();
  const original = app.context.bridgeRequest;
  let resolveStatus;
  app.context.bridgeRequest = route => route === '/edit-status'
    ? new Promise(resolve => { resolveStatus = resolve; }) : original(route);
  const pendingPoll = app.poll(); await app.flush();
  app.element('edit-video').files = [{name: 'video.mp4', size: 100}];
  await app.element('edit-start').onclick();
  resolveStatus({running: false}); await pendingPoll;
  assert.equal(app.element('edit-start').disabled, true);
  assert.match(app.element('edit-status').textContent, /Vídeo recebido/);
});

test('validação recusada preserva resultado anterior e mostra erro', async () => {
  const app = setup({state: {finished: true, output: 'anterior.mp4'}, post: async () => ({ok: false, json: async () => ({error: 'Comando desconhecido'})})});
  await app.flush(); app.element('edit-video').files = [{name: 'video.mp4', size: 100}];
  await app.element('edit-start').onclick();
  assert.match(app.element('edit-status').textContent, /Comando desconhecido/);
  assert.equal(app.element('edited-preview').hidden, false);
  assert.equal(app.element('edit-start').disabled, false);
});

test('carrega estilos antigos válidos, ignora itens corrompidos e ativa modo personalizado', async () => {
  const app = setup({storage: {'n1-edit-styles-v1': JSON.stringify([null, {name: 'Meu estilo', instructions: 'premium'}])}});
  await app.flush(); app.element('edit-engine').value = 'basic';
  app.element('edit-style-list').onchange({target: {value: '0'}});
  assert.equal(app.element('edit-instructions').value, 'premium');
  assert.equal(app.element('edit-engine').value, 'custom');
  assert.equal(app.element('edit-instructions').disabled, false);
});
