const {openBrowser}=require('../ponte-windows/remotion/node_modules/@remotion/renderer');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const url=process.argv[2]||'http://127.0.0.1:8879/',folder=path.resolve('.artifacts/plano-editor');let browser;
const original='Analise todos os vídeos de referência fornecidos e identifique os padrões de cortes, zoom e legendas.';
async function main(){
 browser=await openBrowser('chrome',{browserExecutable:'C:/Program Files/Google/Chrome/Application/chrome.exe',logLevel:'error'});
 const page=await browser.newPage({context:{},logLevel:'error',indent:false,pageIndex:0,onBrowserLog:null}),cdp=page._client();
 await cdp.send('Network.enable');await cdp.send('Network.setBlockedURLs',{urls:['https://accounts.google.com/*']});
 const fixture=fs.readFileSync('.artifacts/referencias/raw-synthetic.mp4').toString('base64');
 await page.evaluateOnNewDocument((text,base64)=>{
   localStorage.setItem('n1-edit-styles-v1',JSON.stringify([{name:'teste 02',instructions:text}]));
   window.__planOriginal=text;window.__planFile=new File([Uint8Array.from(atob(base64),c=>c.charCodeAt(0))],'video.mp4',{type:'video/mp4'});
   window.__planUploads=0;window.__planState={running:false,finished:false};
   const originalFetch=fetch.bind(window);window.fetch=async(input,options={})=>{
     const target=new URL(input,location.href);const json=(value,status=200)=>new Response(JSON.stringify(value),{status,headers:{'Content-Type':'application/json'}});
     if(target.pathname==='/edit-status')return json(window.__planState);
     if(target.pathname==='/edit-assets'){window.__planUploads++;return json({id:String(window.__planUploads).padStart(32,'0')},201);}
     if(target.pathname==='/edit-batch'){window.__planPayload=JSON.parse(options.body);window.__planState={running:true,finished:false};return json({ok:true},202);}
     return originalFetch(input,options);
   };
 },original,fixture);
 const waitFor=async predicate=>{const start=Date.now();while(!await page.evaluate(predicate)){if(Date.now()-start>20000)throw Error('Tempo esgotado no plano do editor');await new Promise(resolve=>setTimeout(resolve,150));}};
 await page.goto({url,timeout:30000});await waitFor(()=>!document.getElementById('edit-start').disabled);
 await page.evaluate(()=>{
   for(const id of ['edit-reference','edit-video']){const transfer=new DataTransfer();transfer.items.add(window.__planFile);const input=document.getElementById(id);input.files=transfer.files;input.dispatchEvent(new Event('change'));}
   const style=document.getElementById('edit-style-list');style.value='0';style.dispatchEvent(new Event('change'));
   document.getElementById('edit-start').click();
 });
 await waitFor(()=>Boolean(window.__planPayload));
 const result=await page.evaluate(()=>({payload:window.__planPayload,uploads:window.__planUploads,original:document.getElementById('edit-analysis-request').value,canonical:document.getElementById('edit-instructions').value,summary:document.getElementById('edit-plan-summary').textContent,busy:document.getElementById('edit-start').disabled,stored:JSON.parse(localStorage.getItem('n1-edit-styles-v1'))[0].instructions}));
 assert.equal(result.original,original);assert.equal(result.stored,original);assert.equal(result.payload.engine,'reference');assert.notEqual(result.payload.instructions,original);assert.equal(result.uploads,2);assert.equal(result.busy,true);assert.match(result.summary,/não copia os cortes/);
 await page.evaluate(()=>{document.getElementById('edit-instructions').value='COMANDO DE ANÁLISE MAGNÉTICA N1';document.getElementById('edit-command-to-analysis').click();});
 assert.equal(await page.evaluate(()=>document.getElementById('view-library').hidden),false);
 assert.equal(await page.evaluate(()=>document.getElementById('reference-command').value),'COMANDO DE ANÁLISE MAGNÉTICA N1');
 fs.writeFileSync(path.join(folder,'browser-editor-plan.json'),JSON.stringify({url,...result,analysisTransfer:true},null,2));console.log(JSON.stringify({url,originalPreserved:true,canonicalSent:result.canonical,uploads:result.uploads,limitsVisible:true,analysisTransfer:true}));
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close({silent:true});});
