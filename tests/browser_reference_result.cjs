// Verifica a prévia e os downloads contra um lote real já concluído na ponte.
const {openBrowser}=require('../ponte-windows/remotion/node_modules/@remotion/renderer');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const url=process.argv[2]||'http://127.0.0.1:8878/';
let browser;
(async()=>{
  browser=await openBrowser('chrome',{browserExecutable:process.env.REMOTION_BROWSER_EXECUTABLE||'C:/Program Files/Google/Chrome/Application/chrome.exe',logLevel:'error'});
  const page=await browser.newPage({context:{},logLevel:'error',indent:false,pageIndex:0,onBrowserLog:null});
  const client=page._client();await client.send('Network.enable');await client.send('Network.setBlockedURLs',{urls:['https://accounts.google.com/*']});
  await page.evaluateOnNewDocument(()=>{
    window.__savedN1=[];
    window.showSaveFilePicker=async()=>({createWritable:async()=>({write:async blob=>window.__savedN1.push({size:blob.size,type:blob.type}),close:async()=>{}})});
  });
  const wait=async predicate=>{const start=Date.now();while(!await page.evaluate(predicate)){if(Date.now()-start>30000)throw Error('Prévia real não carregou');await new Promise(resolve=>setTimeout(resolve,100));}};
  await page.goto({url,timeout:20000});
  await wait(()=>!document.getElementById('edited-preview').hidden&&document.getElementById('edited-preview').readyState>=1);
  const first=await page.evaluate(()=>({duration:document.getElementById('edited-preview').duration,
    rows:document.querySelectorAll('#edit-batch-results .batch-result').length,
    analysis:document.getElementById('edit-reference-analysis').textContent,status:document.getElementById('edit-status').textContent}));
  assert.ok(first.duration>60,JSON.stringify(first));assert.equal(first.rows,2);assert.match(first.analysis,/Referências analisadas: 1/);
  await page.evaluate(()=>document.getElementById('edit-result').click());
  await wait(()=>window.__savedN1.length===1);assert.ok(await page.evaluate(()=>window.__savedN1[0].size>1000000));
  await page.evaluate(()=>document.querySelectorAll('#edit-batch-results .batch-result')[1].querySelector('button').click());
  await wait(()=>{const v=document.getElementById('edited-preview');return v.readyState>=1&&v.duration>3&&v.duration<15;});
  await page.evaluate(()=>document.getElementById('edit-result').click());await wait(()=>window.__savedN1.length===2);
  const second=await page.evaluate(()=>({duration:document.getElementById('edited-preview').duration,downloads:window.__savedN1}));
  assert.notEqual(second.downloads[0].size,second.downloads[1].size);
  await page.evaluate(()=>document.getElementById('ready-panel').scrollIntoView({block:'center'}));
  const screenshot=await client.send('Page.captureScreenshot',{format:'png'});
  const folder=path.resolve('.artifacts/referencias');fs.mkdirSync(folder,{recursive:true});
  fs.writeFileSync(path.join(folder,'interface-resultado-real.png'),Buffer.from((screenshot.value||screenshot).data,'base64'));
  fs.writeFileSync(path.join(folder,'browser-reference-real.json'),JSON.stringify({ok:true,url,first,second},null,2));
  console.log('APROVADO: duas prévias e dois downloads reais com durações e tamanhos distintos.');
})().catch(error=>{console.error(error);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close({silent:true});});
