const {openBrowser}=require('../ponte-windows/remotion/node_modules/@remotion/renderer');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const url=process.argv[2]||'http://127.0.0.1:8879/',folder=path.resolve('.artifacts/plataformas');fs.mkdirSync(folder,{recursive:true});let browser;
async function main(){
 browser=await openBrowser('chrome',{browserExecutable:'C:/Program Files/Google/Chrome/Application/chrome.exe',logLevel:'error'});
 const page=await browser.newPage({context:{},logLevel:'error',indent:false,pageIndex:0,onBrowserLog:null});
 const cdp=page._client();await cdp.send('Network.enable');await cdp.send('Network.setBlockedURLs',{urls:['https://accounts.google.com/*']});
 const errors=[];await cdp.send('Runtime.enable');cdp.on('Runtime.exceptionThrown',event=>errors.push(event.exceptionDetails.text));
 await page.evaluateOnNewDocument(()=>{
  window.__socialJobs=[];window.__socialState={running:false,finished:false,items:[]};
  Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>window.__copiedCommand=text}});
  const original=fetch.bind(window);window.fetch=async(input,options={})=>{
    const target=new URL(input,location.href);
    if(target.pathname==='/reference-jobs'){
      if(options.method==='POST'){
        const payload=JSON.parse(options.body);window.__socialJobs.push(payload);
        window.__socialState=payload.mode==='search'?{running:false,finished:true,done:1,total:1,results:[{url:'https://www.youtube.com/watch?v=BaW_jenozKc',platform:'YouTube',code:'YT-BaW_jenozKc',format:'Vídeo',goal:'Autoridade',title:'Candidato de teste',views:null,supported:true}]}:{running:false,finished:true,done:payload.items.length,total:payload.items.length,items:payload.items.map(row=>({reference:window.N1Platforms.identify(row.url,row.format,row.goal),status:'unavailable',error:'Login requerido (teste)',fallback:'Abra o conteúdo original.'}))};
        return new Response(JSON.stringify({ok:true,job_id:'test'}),{status:202,headers:{'Content-Type':'application/json'}});
      }return new Response(JSON.stringify(window.__socialState),{headers:{'Content-Type':'application/json'}});
    }return original(input,options);
  };
 });
 const waitFor=async predicate=>{const begin=Date.now();while(!await page.evaluate(predicate)){if(Date.now()-begin>20000)throw Error('Tempo esgotado no teste social');await new Promise(resolve=>setTimeout(resolve,100));}};
 await page.goto({url,timeout:30000});await page.evaluate(()=>document.getElementById('tab-library').click());
 await page.evaluate(()=>{
   const entries=[['Instagram','https://instagram.com/reel/ABC123/?igsh=x','Reels','Alcance / viral'],['Instagram','https://instagram.com/stories/teste/123456/','Stories','Engajamento'],['Instagram','https://instagram.com/p/CAROUSEL/','Carrosséis','Vendas'],['TikTok','https://www.tiktok.com/@teste/photo/12345','Carrosséis','Autoridade'],['Pinterest','https://pinterest.com/pin/123456789/','Auto','Autoridade'],['YouTube','https://youtu.be/BaW_jenozKc?si=x','Vídeo','Autoridade']];
   for(const [platform,url,format,goal] of entries){document.querySelector('[data-platform="'+platform+'"]').click();document.getElementById('url').value=url;document.getElementById('link-format').value=format;document.getElementById('link-goal').value=goal;document.getElementById('form').requestSubmit();}
   document.querySelector('[data-platform="YouTube"]').click();document.getElementById('url').value='https://youtube.com/watch?v=BaW_jenozKc&utm_source=duplicate';document.getElementById('form').requestSubmit();
 });assert.equal(await page.evaluate(()=>document.getElementById('total').textContent),'6');
 await page.evaluate(()=>document.getElementById('capture-command').click());
 assert.match(await page.evaluate(()=>document.getElementById('reference-command').value),/IG-STORY-123456/);
 await page.evaluate(()=>document.getElementById('capture-command-copy').click());await waitFor(()=>Boolean(window.__copiedCommand));
 assert.match(await page.evaluate(()=>window.__copiedCommand),/slide a slide/);
 await page.evaluate(()=>{document.getElementById('tab-editor').click();document.getElementById('example-filter').value='Stories';document.getElementById('example-filter').dispatchEvent(new Event('change'));});
 await waitFor(()=>document.querySelectorAll('#example-gallery .reference-link-card').length===1);
 await page.evaluate(()=>{document.getElementById('example-filter').value='Carrosséis';document.getElementById('example-filter').dispatchEvent(new Event('change'));});
 await waitFor(()=>document.querySelectorAll('#example-gallery .reference-link-card').length===2);
 await page.evaluate(()=>{document.getElementById('tab-library').click();document.querySelector('[data-discovery-theme="all"]').click();});
 assert.equal(await page.evaluate(()=>document.querySelectorAll('#discovery-links a').length),4);
 const searchLinks=await page.evaluate(()=>Array.from(document.querySelectorAll('#discovery-links a'),link=>link.href));for(const link of searchLinks)assert.ok(link.startsWith('https:'));
 await page.evaluate(()=>document.getElementById('capture-search-youtube').click());await waitFor(()=>window.__socialJobs.length===1);
 assert.equal(await page.evaluate(()=>window.__socialJobs[0].queries.length),3);
 await waitFor(()=>document.getElementById('capture-results').textContent.includes('Candidato de teste'));
 await page.evaluate(()=>document.getElementById('capture-analyze').click());await waitFor(()=>window.__socialJobs.length===2);
 assert.equal(await page.evaluate(()=>window.__socialJobs[1].items.length),6);
 await waitFor(()=>document.getElementById('capture-results').textContent.includes('Login requerido'));
 await page.evaluate(()=>{document.getElementById('links-batch').value='https://www.tiktok.com/@teste/photo/12345\nhttps://www.pinterest.com/pin/987654321/\nhttps://bad.example/post';document.getElementById('links-batch-add').click();});
 assert.equal(await page.evaluate(()=>document.getElementById('total').textContent),'7');
 assert.match(await page.evaluate(()=>document.getElementById('notice').textContent),/1 repetida/);
 await page.evaluate(()=>document.getElementById('capture-curated').click());await waitFor(()=>document.getElementById('capture-results').textContent.includes('5 prompts'));
 for(const width of [1440,390]){await page.setViewport({width,height:1000,deviceScaleFactor:1});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));}
 await page.goto({url,timeout:30000});assert.equal(await page.evaluate(()=>document.getElementById('total').textContent),'7');
 assert.deepEqual(errors,[]);const result={url,canonicalLinks:7,bulkImport:true,curatedCandidates:true,duplicateTrackingRemoved:true,stories:1,carousels:2,platformSearches:4,themes:3,analysisFailuresVisible:true,persistence:true,errors};fs.writeFileSync(path.join(folder,'browser-social.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close({silent:true});});
