const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

function setup({state = {}, capabilities, post, storage, plan} = {}) {
  const elements = new Map(), timers = new Map(), requests = [], events = {},planRequests=[];
  const makeElement=()=>({value:'',files:[],style:{},dataset:{},checked:false,hidden:true,disabled:false,textContent:'',children:[],
    after(n){elements.set(n.id,n);},pause(){},load(){},setAttribute(name,value){this[name]=value;},removeAttribute(name){delete this[name];},replaceChildren(...children){this.children=children;},
    dispatchEvent(event){this["on"+event.type]?.(event);},addEventListener(){},append(...children){this.children.push(...children);},add(){},click(){},remove(){},showModal(){this.open=true;},close(){this.open=false;}});
  const element = id => {
    if (!elements.has(id)) elements.set(id,makeElement());
    return elements.get(id);
  };
  element('edit-engine').value = 'custom';
  const data = new Map(Object.entries(storage || {}));
  const context = {
    $: element, Event: function(type){this.type=type;}, BRIDGE_URL: 'http://bridge', console, Option: function() {},
    localStorage: {getItem: key => data.get(key), setItem: (key, value) => data.set(key, value)},
    document: {querySelector(){return null;},addEventListener() {}, hidden: false, body: {appendChild() {}}, createElement: makeElement},
    window: {addEventListener: (name, fn) => events[name] = fn},
    URL: {createObjectURL: () => 'blob:preview', revokeObjectURL() {}},
    setTimeout: (fn, delay) => { const key = Symbol(); timers.set(key, {fn, delay}); return key; },
    clearTimeout: key => timers.delete(key),
    bridgeRequest: async (route,options) => {
      if(route==='/edit-status')return {...state};
      if(route==='/edit-plan'){const payload=JSON.parse(options.body);planRequests.push(payload);return typeof plan==='function'?plan(payload):plan||{engine:payload.engine,instructions:payload.instructions,request_type:'commands',applied:[],warnings:[],original_text:payload.instructions};}
      return capabilities||{api_version:2,instruction_plan:true,custom:true,basic:true,remotion:true,reference:true,professional:true,batch:true};
    },
    fetch: async (url, options) => {
      requests.push({url, options});
      if (options?.method === 'POST') return post ? post(url,options) : {ok: true, json: async () => url.includes('/edit-assets?')?{id:String(requests.length).padStart(32,'0')}:{ok: true}};
      return {ok: true, blob: async () => ({size: 8, type: 'video/mp4'})};
    }
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '..', 'editor-n1.js'), 'utf8'), context);
  let recovered=false;
  const flush = async () => { for (let i = 0; i < 20; i++) await Promise.resolve(); if(!recovered && element('edit-recover').hidden===false){recovered=true;element('edit-recover').onclick();for(let i=0;i<20;i++)await Promise.resolve();} };
  const poll = async () => {
    const entry = [...timers].find(([, value]) => value.delay === 5000);
    assert.ok(entry, 'consulta deve continuar agendada'); timers.delete(entry[0]);
    await entry[1].fn(); await flush();
  };
  return {element, state, requests, flush, poll, context, events, data,planRequests};
}

test('interface contém os elementos usados pelo controle de edição', () => {
  const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
  const script = fs.readFileSync(path.join(__dirname, '..', 'editor-n1.js'), 'utf8');
  const dynamic=fs.readFileSync(path.join(__dirname,'..','vision-pro.js'),'utf8');
  const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(match => match[1]);
  assert.equal(new Set(ids).size, ids.length, 'IDs devem ser únicos');
  for (const match of script.matchAll(/\$\('([^']+)'\)/g)) assert.ok(ids.includes(match[1])||dynamic.includes('id=\"'+match[1]+'\"')||dynamic.includes(".id='"+match[1]+"'")||match[1]==='edit-recover', match[1]);
  assert.match(html, /<script src="editor-n1.js(?:\?[^"]+)?" defer><\/script>/);
});

test('recupera resultado e remove somente o editado pela Ponte', async () => {
  const state={finished:true,output:'resultado.mp4',job_id:'job-1'};
  const app=setup({state,capabilities:{delete_result:true},post:async(url,options)=>{
    assert.ok(url.endsWith('/edit-delete'));
    assert.deepEqual(JSON.parse(options.body),{job_id:'job-1',item:null,output:'resultado.mp4'});
    state.output='';return {ok:true,json:async()=>({deleted:true})};
  }});
  await app.flush();assert.equal(app.element('edited-preview').hidden,false);
  assert.equal(app.element('edit-result').disabled,false);
  await app.element('edit-delete').onclick();await app.flush();await app.poll();
  assert.equal(app.element('edited-preview').hidden,true);
  assert.equal(app.element('edit-result').disabled,true);
  assert.equal(app.requests.filter(request=>request.options?.method==='POST').length,1);
});

test('bloqueia reenvio durante edição e recupera o resultado', async () => {
  const app = setup({state: {running: true,job_id:'live-job'}}); await app.flush();
  assert.equal(app.element('edit-start').disabled, true);
  await app.element('edit-start').onclick(); assert.equal(app.requests.length, 0);
  Object.assign(app.state, {running: false, finished: true, output: 'novo.mp4'});
  await app.poll(); assert.equal(app.element('edit-start').disabled, true);
  assert.equal(app.element('edited-preview').hidden, false);
});

test('reconecta automaticamente após falha temporária de consulta', async () => {
  const app = setup(); await app.flush();
  const original = app.context.bridgeRequest;
  app.context.bridgeRequest = async () => { throw Error('offline'); };
  await app.poll(); assert.equal(app.element('edit-start').disabled, true);
  app.context.bridgeRequest = original;
  app.element('edit-video').files = [{name:'video.mp4',size:100}];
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
  app.context.bridgeRequest = (route,...args) => route === '/edit-status'
    ? new Promise(resolve => { resolveStatus = resolve; }) : original(route,...args);
  const pendingPoll = app.poll(); await app.flush();
  app.element('edit-video').files = [{name: 'video.mp4', size: 100}];
  await app.element('edit-start').onclick();
  resolveStatus({running: false}); await pendingPoll;
  assert.equal(app.element('edit-start').disabled, true);
  assert.match(app.element('edit-status').textContent, /Vídeo recebido/);
});

test('validação recusada oculta edição anterior sem apagar arquivo e mostra erro', async () => {
  const app = setup({state: {finished: true, output: 'anterior.mp4'}, post: async () => ({ok: false, json: async () => ({error: 'Comando desconhecido'})})});
  await app.flush(); app.element('edit-video').files = [{name: 'video.mp4', size: 100}];
  await app.element('edit-start').onclick();
  assert.match(app.element('edit-status').textContent, /Comando desconhecido/);
  assert.equal(app.element('edited-preview').hidden, true);
  assert.equal(app.requests.some(row=>row.url.endsWith('/edit-delete')),false);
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

test('selecionar referência ativa o modo que a aplica a todos os vídeos do lote',async()=>{
  const app=setup();await app.flush();
  app.element('edit-video').files=[{name:'um.mp4',size:100},{name:'dois.mp4',size:100}];
  app.element('edit-reference').files=[{name:'ref.mp4',size:100}];
  app.events['n1-reference-change']();
  assert.equal(app.element('edit-engine').value,'reference');
  await app.element('edit-start').onclick();
  const submit=app.requests.find(request=>request.url.endsWith('/edit-batch'));
  assert.ok(submit);const body=JSON.parse(submit.options.body);
  assert.equal(body.engine,'reference');assert.equal(body.videos.length,2);assert.equal(body.references.length,1);
  assert.equal(app.requests.filter(request=>request.url.includes('/edit-assets?')).length,3);
});

test('referência nunca é ignorada silenciosamente por outro motor',async()=>{
  const app=setup();await app.flush();
  app.element('edit-video').files=[{name:'video.mp4',size:100}];
  app.element('edit-reference').files=[{name:'ref.mp4',size:100}];
  await app.element('edit-start').onclick();
  assert.equal(app.requests.length,0);assert.match(app.element('edit-status').textContent,/Escolha Editar com referência/);
});

test('resultado de lote parcial permite baixar o vídeo concluído pelo seu índice',async()=>{
  const app=setup({state:{finished:true,job_id:'lote',error:'Falha em um vídeo',items:[
    {name:'ok.mp4',status:'completed',output:'ok.mp4'}, {name:'falha.mp4',status:'error',output:'',error:'Falhou'}]}});
  await app.flush();
  assert.equal(app.element('edited-preview').hidden,false);
  assert.equal(app.element('edit-batch-results').children.length,2);
  await app.element('edit-result').onclick();
  assert.ok(app.requests.some(request=>request.url.endsWith('/edit-result?item=0')));
  assert.match(app.element('edit-status').textContent,/Download solicitado/);
});

test('carregar um estilo mantém a aplicação das referências selecionadas',async()=>{
  const app=setup({storage:{'n1-edit-styles-v1':JSON.stringify([{name:'Meu estilo',instructions:'premium'}])}});await app.flush();
  app.element('edit-reference').files=[{name:'ref.mp4',size:100}];app.events['n1-reference-change']();
  app.element('edit-style-list').onchange({target:{value:'0'}});
  assert.equal(app.element('edit-engine').value,'reference');
  assert.equal(app.element('edit-instructions').value,'premium');
});

test('modelo profissional usa a fila de referência e mantém a escolha ao selecionar arquivos',async()=>{
  const app=setup();await app.flush();
  app.element('edit-engine').value='professional';app.element('edit-engine').onchange();
  app.element('edit-reference').files=[{name:'ref.mp4',size:100}];app.events['n1-reference-change']();
  app.element('edit-video').files=[{name:'bruto.mp4',size:100}];
  assert.equal(app.element('edit-engine').value,'professional');
  assert.equal(app.element('edit-instructions').disabled,false);
  await app.element('edit-start').onclick();
  const request=app.requests.find(r=>r.url.endsWith('/edit-batch'));
  assert.ok(request);
  assert.equal(JSON.parse(request.options.body).engine,'professional');
  assert.equal(JSON.parse(request.options.body).references.length,1);
});

test('modelo profissional exige referência antes de enviar uploads',async()=>{
  const app=setup();await app.flush();
  app.element('edit-engine').value='professional';
  app.element('edit-video').files=[{name:'bruto.mp4',size:100}];
  await app.element('edit-start').onclick();
  assert.equal(app.requests.length,0);
  assert.match(app.element('edit-status').textContent,/referência/);
});

test('pedido de análise da referência usa plano antes do upload e preserva o texto original',async()=>{
  const original='Analise todos os vídeos de referência fornecidos e identifique os padrões de cortes, zoom e legendas.';
  const app=setup({plan:{engine:'reference',instructions:'zoom, legendas por frases',request_type:'reference_intent',original_text:original,applied:['Analisar referências'],warnings:['Não reconstrói todos os cortes.']}});await app.flush();
  app.element('edit-reference').files=[{name:'ref.mp4',size:100}];app.events['n1-reference-change']();
  app.element('edit-video').files=[{name:'bruto.mp4',size:100}];app.element('edit-instructions').value=original;
  await app.element('edit-start').onclick();
  assert.equal(app.planRequests[0].instructions,original);
  assert.equal(app.element('edit-instructions').value,original);
  assert.match(app.element('edit-plan-summary').textContent,/Não reconstrói/);
  const request=app.requests.find(row=>row.url.endsWith('/edit-batch'));assert.equal(JSON.parse(request.options.body).instructions,'zoom, legendas por frases');
});

test('comando de pesquisa inválido não envia vídeos e pode ser encaminhado à análise',async()=>{
  const app=setup({plan:()=>{throw Error('Use Captação de referências.');}});await app.flush();
  app.element('edit-video').files=[{name:'bruto.mp4',size:100}];app.element('edit-instructions').value='COMANDO DE ANÁLISE MAGNÉTICA N1';
  await app.element('edit-start').onclick();assert.equal(app.requests.length,0);assert.match(app.element('edit-status').textContent,/Captação/);
  let received;app.context.window.N1Capture={useText:text=>{received=text;}};app.element('edit-command-to-analysis').onclick();assert.equal(received,'COMANDO DE ANÁLISE MAGNÉTICA N1');
});
