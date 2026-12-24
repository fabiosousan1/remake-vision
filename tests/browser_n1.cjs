// Navegador real pelo renderizador já instalado; sem instalar Playwright.
const {openBrowser} = require('../ponte-windows/remotion/node_modules/@remotion/renderer');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

const url = process.argv[2] || 'http://127.0.0.1:8877/';
const output = path.resolve(process.env.N1_BROWSER_ARTIFACT_DIR || '.artifacts/validacao_n1');
fs.mkdirSync(output, {recursive: true});
const fixture = fs.readFileSync(path.resolve(process.argv[3] || '.artifacts/validacao_n1/entrada_fala.mp4')).toString('base64');
const browserPath = process.env.REMOTION_BROWSER_EXECUTABLE || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const results = [], errors = [];
let browser;

async function main() {
  browser = await openBrowser('chrome', {browserExecutable: browserPath, logLevel: 'error'});
  const page = await browser.newPage({context: {}, logLevel: 'error', indent: false, pageIndex: 0, onBrowserLog: null});
  const cdp = page._client();
  await cdp.send('Network.enable');
  await cdp.send('Network.setBlockedURLs', {urls: ['https://accounts.google.com/*']});
  await cdp.send('Runtime.enable');
  cdp.on('Runtime.exceptionThrown', event => errors.push(event.exceptionDetails.exception?.description || event.exceptionDetails.text));
  await page.evaluateOnNewDocument((base64) => {
    window.__n1Calls = []; window.__n1Saved = []; window.__n1State = {running: false, finished: false};
    window.confirm = () => true;
    const bytes = Uint8Array.from(atob(base64), c => c.charCodeAt(0));
    window.__n1File = new File([bytes], 'teste.mp4', {type: 'video/mp4'});
    window.showSaveFilePicker = async () => {
      if (window.__n1CancelSave) throw new DOMException('Cancelado', 'AbortError');
      return {createWritable: async () => ({write: async blob => window.__n1Saved.push({size: blob.size, type: blob.type, text: blob.type.startsWith('video/') ? '' : await blob.text()}), close: async () => {}})};
    };
    Object.defineProperty(navigator, 'clipboard', {value: {writeText: async text => { window.__n1Clipboard = text; }}});
    window.google = {accounts: {oauth2: {
      initTokenClient: config => ({requestAccessToken: () => {
        window.__n1Calls.push({action: 'oauth', scope: config.scope});
        config.callback({access_token: 'synthetic-test-token', expires_in: 3600});
      }}), revoke: (_, callback) => callback()
    }}};
    const originalFetch = window.fetch.bind(window);
    window.fetch = async (input, options = {}) => {
      const endpoint = new URL(String(input), location.href);
      const route = endpoint.pathname;
      window.__n1Calls.push({url: endpoint.href, method: options.method || 'GET', headers: options.headers || {},body:typeof options.body==='string'?options.body:undefined});
      const json = (value, status = 200) => new Response(JSON.stringify(value), {status, headers: {'Content-Type': 'application/json'}});
      if (endpoint.hostname === 'docs.googleapis.com') return json({body: {content: [{paragraph: {elements: [{textRun: {content: 'https://www.pinterest.com/pin/123456789/'}}]}}]}});
      if (endpoint.hostname === 'www.googleapis.com' && endpoint.searchParams.has('alt')) return new Response(window.__n1File, {headers: {'Content-Type': 'video/mp4'}});
      if (endpoint.hostname === 'www.googleapis.com') return json({files: [{id: 'synthetic-video', name: 'teste.mp4', mimeType: 'video/mp4'}]});
      if (endpoint.origin === location.origin) {
        if (route === '/edit-status') return json(window.__n1State);
        if (route === '/edit-result') return new Response(window.__n1File, {headers: {'Content-Type': 'video/mp4'}});
        if (route === '/edit' && options.method === 'POST') { window.__n1State = {running: true, finished: false}; return json({ok: true}, 202); }
        if (route === '/edit-assets') {window.__n1AssetIndex=(window.__n1AssetIndex||0)+1;return json({id:String(window.__n1AssetIndex).padStart(32,'0')},201);}
        if (route === '/edit-batch') {window.__n1State={running:true,finished:false,job_id:'reference-batch',stage:'analisando_referencias',items:[],total:2,completed:0};return json({ok:true},202);}
        if (route === '/drive-save') return json({ok: true});
        if (route === '/download') return json({accepted: 1}, 202);
        if (route === '/status') return json({ok:true,paired:true,pairing_required:false,running: false, done: 1, total: 1, errors: []});
      }
      return originalFetch(input, options);
    };
  }, fixture);
  const evaluate = fn => page.evaluate(fn);
  const waitFor = async (predicate, label) => {
    const start = Date.now();
    while (!await evaluate(predicate)) {
      if (Date.now() - start > 12000) throw Error('Tempo esgotado: ' + label);
      await new Promise(resolve => setTimeout(resolve, 50));
    }
  };
  const click = id => page.evaluate(id => document.getElementById(id).click(), id);
  const check = async (name, fn) => { await fn(); results.push(name); console.log('APROVADO ' + name); };
  await page.goto({url, timeout: 20000});
  await waitFor(() => !document.getElementById('edit-start').disabled, 'inicialização');
  await check('navegação entre abas e atalho de conexões', async () => {
    await click('tab-library'); assert.equal(await evaluate(() => document.getElementById('view-library').hidden), false);
    await click('tab-connections'); assert.equal(await evaluate(() => document.getElementById('view-connections').hidden), false);
    await click('tab-editor');
    await evaluate(() => document.querySelector('[data-go="connections"]').click());
    assert.equal(await evaluate(() => document.getElementById('view-connections').hidden), false);
    await evaluate(() => document.querySelector('nav [data-go="editor"]').click());
    assert.equal(await evaluate(() => document.getElementById('view-editor').hidden), false);
  });
  await check('redes sociais, formulário, busca e exclusão de links', async () => {
    await click('tab-library');
    await evaluate(() => {
      const hosts = {Instagram: 'instagram.com/reel/teste', TikTok: 'tiktok.com/@teste/video/1', YouTube: 'youtu.be/BaW_jenozKc', Pinterest: 'pinterest.com/pin/123456789/', Facebook: 'facebook.com/watch/teste'};
      for (const button of document.querySelectorAll('[data-platform]')) {
        button.click(); document.getElementById('url').value = 'https://' + hosts[button.dataset.platform];
        document.getElementById('form').requestSubmit();
      }
    });
    assert.equal(await evaluate(() => document.getElementById('total').textContent), '5');
    await evaluate(() => {document.getElementById('search').value = 'youtu';document.getElementById('search').dispatchEvent(new Event('input'));});
    assert.equal(await evaluate(() => document.querySelectorAll('#items .card').length), 1);
    await evaluate(() => {document.getElementById('search').value = '';document.getElementById('search').dispatchEvent(new Event('input'));document.querySelector('#items .delete').click();});
    assert.equal(await evaluate(() => document.getElementById('total').textContent), '4');
  });
  await check('exportação TXT, backup JSON, cópia e importação', async () => {
    await click('export'); await waitFor(() => window.__n1Saved.length === 1, 'TXT');
    await click('backup'); await waitFor(() => window.__n1Saved.length === 2, 'backup');
    await click('copy'); assert.match(await evaluate(() => window.__n1Clipboard), /https:/);
    await evaluate(() => {
      const input = document.getElementById('file'), transfer = new DataTransfer();
      transfer.items.add(new File([JSON.stringify([{url:'https://instagram.com/reel/importado',category:12}])], 'teste.json', {type:'application/json'}));
      input.files = transfer.files;input.dispatchEvent(new Event('change'));
    });
    await waitFor(() => document.getElementById('notice').textContent.includes('1 referências importadas'), 'importação');
    await click('import'); // Abre o seletor no navegador isolado, sem escolher arquivos pessoais.
    await cdp.send('Page.handleFileChooser', {action: 'cancel'}).catch(() => {});
  });
  await check('galeria IndexedDB, filtro e seleção de referência', async () => {
    await evaluate(() => {
      const input = document.getElementById('example-videos'), transfer = new DataTransfer(); transfer.items.add(window.__n1File);
      input.files=transfer.files;input.dispatchEvent(new Event('change'));
    });
    await waitFor(() => document.getElementById('example-message').textContent.includes('Referências salvas'), 'galeria');
    await click('tab-editor');
    await evaluate(() => document.querySelector('#example-gallery button[data-reference]').click());
    assert.equal(await evaluate(() => document.getElementById('reference-preview').hidden), false);
    assert.equal(await evaluate(() => document.getElementById('edit-engine').value), 'vision');
    await evaluate(() => {document.getElementById('example-filter').value='Stories';document.getElementById('example-filter').dispatchEvent(new Event('change'));});
    await waitFor(() => document.getElementById('example-gallery').textContent.includes('Stories'), 'filtro Stories');
    await evaluate(() => {document.getElementById('example-filter').value='Reels';document.getElementById('example-filter').dispatchEvent(new Event('change'));});
    await waitFor(() => Boolean(document.querySelector('#example-gallery button[data-reference]')), 'filtro Reels');
    await evaluate(() => {for(const button of document.querySelectorAll('#example-gallery button:not([data-reference])'))button.click();});
  });
  await check('conectar, importar e desconectar Google Docs (respostas simuladas)', async () => {
    await click('tab-connections'); await evaluate(()=>{const input=document.getElementById('google-doc-url');input.value='https://docs.google.com/document/d/synthetic-doc-id/edit';input.dispatchEvent(new Event('input'));}); await click('google-connect'); await click('google-import');
    await waitFor(() => document.getElementById('google-status').textContent.includes('Documento lido'), 'Google Docs');
    await click('google-disconnect'); assert.match(await evaluate(() => document.getElementById('google-status').textContent), /desconectada/);
  });
  await check('Google Drive, atualizar e baixar vídeo (respostas simuladas)', async () => {
    await evaluate(()=>{const input=document.getElementById('drive-folder-url');input.value='https://drive.google.com/drive/folders/synthetic-folder-id';input.dispatchEvent(new Event('input'));}); await click('drive-connect'); await waitFor(() => document.querySelectorAll('#drive-list button').length === 1, 'Drive');
    await click('drive-sync'); await waitFor(() => document.querySelectorAll('#drive-list button').length === 1, 'atualizar Drive');
    await evaluate(() => document.querySelector('#drive-list button').click());
    await waitFor(() => document.getElementById('drive-status').textContent.startsWith('Salvo'), 'download Drive');
  });
  await check('download de Pins solicita confirmação e chama a ponte (simulado)', async () => {
    await click('bridge-download');
    await waitFor(() => window.__n1Calls.some(call => call.url?.endsWith('/download') && call.method === 'POST'), 'Pins');
  });
  await check('estilos salvos, prévia bruta e envio do motor escolhido', async () => {
    await click('tab-editor');
    await click('edit-reference-clear');
    await evaluate(() => {
      document.getElementById('edit-instructions').value='premium, zoom';document.getElementById('edit-style-name').value='Teste N1';
    });
    await click('edit-style-save');
    await evaluate(() => {
      document.getElementById('edit-engine').value='basic';document.getElementById('edit-engine').dispatchEvent(new Event('change'));
      document.getElementById('edit-style-list').value='0';document.getElementById('edit-style-list').dispatchEvent(new Event('change'));
      const input=document.getElementById('edit-video'),transfer=new DataTransfer();transfer.items.add(window.__n1File);input.files=transfer.files;input.dispatchEvent(new Event('change'));
    });
    assert.equal(await evaluate(() => document.getElementById('edit-engine').value), 'custom');
    assert.equal(await evaluate(() => document.getElementById('raw-preview').hidden), false);
    await click('edit-start');
    await waitFor(() => window.__n1Calls.some(call => call.url?.includes('/edit?engine=custom') && call.method === 'POST'), 'envio');
    assert.equal(await evaluate(() => document.getElementById('edit-start').disabled), true);
  });
  await check('resultado, download, cancelamento e confirmação de remoção', async () => {
    await evaluate(() => {window.__n1State={running:false,finished:true,output:'synthetic.mp4'};window.dispatchEvent(new Event('focus'));});
    await waitFor(() => !document.getElementById('edited-preview').hidden, 'prévia final');
    const count=await evaluate(() => window.__n1Saved.length);await click('edit-result');
    await waitFor(() => window.__n1Saved.length>2 && !document.getElementById('edit-result').disabled, 'MP4');
    assert.equal(await evaluate(() => window.__n1Saved.length),count+1);
    await evaluate(() => {window.__n1CancelSave=true;});await click('edit-result');
    await waitFor(() => document.getElementById('edit-status').textContent.includes('cancelado'), 'cancelamento');
    await click('edit-delete');assert.equal(await evaluate(() => document.getElementById('delete-video-dialog').open), true);
    await evaluate(() => document.querySelector('#delete-video-dialog form button').click());
    assert.equal(await evaluate(() => document.getElementById('edited-preview').hidden), false);
    await click('edit-delete');await click('delete-video-yes');
    assert.equal(await evaluate(() => document.getElementById('edited-preview').hidden), true);
  });
  await check('duas referências são enviadas e aplicadas a dois vídeos do lote',async()=>{
    await evaluate(()=>{
      window.__n1CancelSave=false;
      const refs=new DataTransfer(),videos=new DataTransfer();
      for(let index=1;index<=2;index++){
        refs.items.add(new File([window.__n1File],'referencia-'+index+'.mp4',{type:'video/mp4'}));
        videos.items.add(new File([window.__n1File],'bruto-'+index+'.mp4',{type:'video/mp4'}));
      }
      document.getElementById('edit-reference').files=refs.files;document.getElementById('edit-reference').dispatchEvent(new Event('change'));
      document.getElementById('edit-video').files=videos.files;document.getElementById('edit-video').dispatchEvent(new Event('change'));
      document.getElementById('edit-instructions').value='';
    });
    assert.equal(await evaluate(()=>document.getElementById('edit-engine').value),'vision');
    await click('edit-start');
    await waitFor(()=>window.__n1Calls.some(call=>call.url?.endsWith('/edit-batch')),'lote com referência');
    const payload=await evaluate(()=>JSON.parse(window.__n1Calls.find(call=>call.url?.endsWith('/edit-batch')).body));
    assert.equal(payload.references.length,2);assert.equal(payload.videos.length,2);assert.equal(payload.engine,'vision');
    await evaluate(()=>{
      window.__n1State={running:false,finished:true,job_id:'reference-batch',reference_count:2,completed:1,total:2,
        reference_profile:{destaque:'F28C28',ritmo:3.2,layout:'inteiro'},
        items:[{name:'bruto-1.mp4',status:'completed',output:'ref-result.mp4'},
               {name:'bruto-2.mp4',status:'error',output:'',error:'Falha isolada de teste'}]};
      window.dispatchEvent(new Event('focus'));
    });
    await waitFor(()=>document.querySelectorAll('#edit-batch-results .batch-result').length===2,'resultados do lote');
    await waitFor(()=>!document.getElementById('edited-preview').hidden,'prévia do lote');
    assert.match(await evaluate(()=>document.getElementById('edit-reference-analysis').textContent),/Referências analisadas: 2/);
    await evaluate(()=>{window.__n1BeforeBatchDownload=window.__n1Saved.length;});await click('edit-result');
    await waitFor(()=>window.__n1Saved.length===window.__n1BeforeBatchDownload+1,'download do item concluído');
    assert.ok(await evaluate(()=>window.__n1Calls.some(call=>call.url?.includes('/edit-result?item=0'))));
  });
  await check('modelo profissional selecionado envia referências pela fila',async()=>{
    await evaluate(()=>{
      window.__n1Calls=[];
      document.getElementById('vision-preset').value='legacy';document.getElementById('vision-preset').dispatchEvent(new Event('change'));const select=document.getElementById('edit-engine');select.value='professional';select.dispatchEvent(new Event('change'));
      document.getElementById('edit-reference').dispatchEvent(new Event('change'));
    });
    assert.equal(await evaluate(()=>document.getElementById('edit-engine').value),'professional');
    assert.match(await evaluate(()=>document.getElementById('edit-start').textContent),/modelo profissional/);
    await click('edit-start');
    await waitFor(()=>window.__n1Calls.some(call=>call.url?.endsWith('/edit-batch')),'lote profissional');
    const payload=await evaluate(()=>JSON.parse(window.__n1Calls.find(call=>call.url?.endsWith('/edit-batch')).body));
    assert.equal(payload.engine,'professional');assert.equal(payload.references.length,2);
  });
  await check('layout desktop e celular sem rolagem horizontal', async () => {
    for (const [width,height,name] of [[1440,1000,'desktop'],[390,844,'celular']]) {
      await page.setViewport({width,height,deviceScaleFactor:1});
      for (const tab of ['tab-editor','tab-library','tab-connections']) {
        await click(tab);
        const size=await evaluate(() => ({width:innerWidth,scroll:document.documentElement.scrollWidth}));
        assert.ok(size.scroll<=size.width+1, `${name} ${tab}: ${JSON.stringify(size)}`);
      }
      await click('tab-editor');
      await evaluate(() => window.scrollTo(0,0));
      const screenshot=await cdp.send('Page.captureScreenshot',{format:'png'});
      fs.writeFileSync(path.join(output,'site_'+name+'.png'),Buffer.from((screenshot.value||screenshot).data,'base64'));
    }
  });
  await check('reabertura preserva estilos, links e galeria', async () => {
    await page.goto({url,timeout:20000});
    await waitFor(() => document.querySelectorAll('#edit-style-list option').length===2, 'estilo persistido');
    await waitFor(() => Boolean(document.querySelector('#example-gallery button[data-reference]')), 'galeria persistida');
    assert.ok(Number(await evaluate(() => document.getElementById('total').textContent))>=4);
  });
  assert.deepEqual(errors,[],'Erros JavaScript no navegador');
  fs.writeFileSync(path.join(output,'browser-results.json'),JSON.stringify({url,results,errors,externalServices:'Google, Drive e Pinterest simulados; nenhuma conta pessoal acessada'},null,2));
}

main().catch(error=>{console.error(error);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close({silent:true});});
