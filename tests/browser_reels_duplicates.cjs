const {openBrowser}=require('../ponte-windows/remotion/node_modules/@remotion/renderer');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const url=process.argv[2]||'http://127.0.0.1:8765/';
const folder=path.resolve('.artifacts/reels-dedup');fs.mkdirSync(folder,{recursive:true});
let browser;
async function main(){
 browser=await openBrowser('chrome',{browserExecutable:'C:/Program Files/Google/Chrome/Application/chrome.exe',logLevel:'error'});
 const page=await browser.newPage({context:{},logLevel:'error',indent:false,pageIndex:0,onBrowserLog:null});
 const cdp=page._client();await cdp.send('Network.enable');await cdp.send('Network.setBlockedURLs',{urls:['https://accounts.google.com/*']});
 const waitFor=async fn=>{const start=Date.now();while(!await page.evaluate(fn)){if(Date.now()-start>30000)throw Error('Tempo esgotado na deduplicação');await new Promise(resolve=>setTimeout(resolve,150));}};
 await page.goto({url,timeout:30000});await waitFor(()=>document.querySelectorAll('[data-local-reference]').length>0);
 const baseline=await page.evaluate(()=>document.querySelectorAll('.reel-card').length);
 const fixture=fs.readFileSync('.artifacts/referencias/raw-synthetic.mp4').toString('base64');
 await page.evaluate(async base64=>{
  const response=await fetch(document.querySelector('[data-local-reference] video').src),local=new File([await response.blob()],'renomeado.mp4',{type:'video/mp4'});
  const bytes=Uint8Array.from(atob(base64),c=>c.charCodeAt(0)),unique=new File([bytes],'unico.mp4',{type:'video/mp4'});
  const db=await new Promise((resolve,reject)=>{const req=indexedDB.open('remake-reference-library',1);req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);});
  await new Promise((resolve,reject)=>{
    const tx=db.transaction('videos','readwrite'),store=tx.objectStore('videos');
    for(const [file,goal] of [[local,'Autoridade'],[new File([local],'outra-copia.mp4',{type:'video/mp4'}),'Vendas'],[unique,'Engajamento'],[new File([unique],'unico-repetido.mp4',{type:'video/mp4'}),'Alcance / viral']])store.add({file,goal});
    tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);
  });db.close();
 },fixture);
 await page.goto({url,timeout:30000});
 await waitFor(()=>document.querySelectorAll('[data-local-reference]').length>0&&document.querySelectorAll('.reel-card').length===Number(document.querySelectorAll('[data-local-reference]').length)+1);
 const keys=await page.evaluate(()=>Array.from(document.querySelectorAll('.reel-card'),card=>card.dataset.referenceKey));
 assert.equal(keys.length,baseline+1);assert.equal(new Set(keys).size,keys.length);
 assert.ok(!keys.includes('f01ee4e9d01d4ca75e732495be40c51a12eddb1affb50b5aec4ab1241ae298b5'));
 await page.evaluate(base64=>{
   const bytes=Uint8Array.from(atob(base64),c=>c.charCodeAt(0)),transfer=new DataTransfer();
   transfer.items.add(new File([bytes],'mais-uma-copia.mp4',{type:'video/mp4'}));
   const input=document.getElementById('example-videos');input.files=transfer.files;input.dispatchEvent(new Event('change'));
 },fixture);
 await waitFor(()=>document.getElementById('example-message').textContent.includes('1 repetida(s) ignorada(s)'));
 assert.equal(await page.evaluate(()=>document.querySelectorAll('.reel-card').length),baseline+1);
 const stored=await page.evaluate(async()=>{
   const db=await new Promise(resolve=>{const req=indexedDB.open('remake-reference-library',1);req.onsuccess=()=>resolve(req.result);});
   const rows=await new Promise(resolve=>{const req=db.transaction('videos').objectStore('videos').getAll();req.onsuccess=()=>resolve(req.result);});db.close();
   return {count:rows.length,hashed:rows.every(row=>/^[0-9a-f]{64}$/.test(row.sha256))};
 });assert.equal(stored.count,4);assert.equal(stored.hashed,true);
 const result={url,baseline,afterLegacyDuplicates:keys.length,uniqueKeys:true,renamedCopiesHidden:true,reimportPrevented:true,originalBrowserFilesPreserved:stored.count,hashMigration:stored.hashed};
 fs.writeFileSync(path.join(folder,'duplicates.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close({silent:true});});
