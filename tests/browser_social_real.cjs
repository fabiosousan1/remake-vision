const {openBrowser}=require('../ponte-windows/remotion/node_modules/@remotion/renderer');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const url=process.argv[2]||'http://127.0.0.1:8765/#biblioteca',folder=path.resolve('.artifacts/plataformas');let browser;
async function main(){
 browser=await openBrowser('chrome',{browserExecutable:'C:/Program Files/Google/Chrome/Application/chrome.exe',logLevel:'error'});
 const page=await browser.newPage({context:{},logLevel:'error',indent:false,pageIndex:0,onBrowserLog:null}),cdp=page._client();
 await cdp.send('Network.enable');await cdp.send('Network.setBlockedURLs',{urls:['https://accounts.google.com/*']});
 const errors=[];await cdp.send('Runtime.enable');cdp.on('Runtime.exceptionThrown',event=>errors.push(event.exceptionDetails.text));
 await page.setViewport({width:1440,height:1100,deviceScaleFactor:1});await page.goto({url,timeout:30000});
 const started=Date.now();while(!await page.evaluate(()=>document.querySelectorAll('#capture-results details').length===2)){if(Date.now()-started>30000)throw Error('Relatórios reais não apareceram');await new Promise(resolve=>setTimeout(resolve,150));}
 const count=await page.evaluate(()=>document.querySelectorAll('#capture-results .card').length);assert.equal(count,2);
 await page.evaluate(()=>document.querySelector('#capture-results .card button').click());
 const command=await page.evaluate(()=>document.getElementById('reference-command').value);assert.match(command,/DADOS OBSERVADOS/);assert.match(command,/speech/);
 await page.evaluate(()=>document.querySelector('.capture-panel').scrollIntoView({block:'start'}));
 const shot=await cdp.send('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(folder,'captacao-real-desktop.png'),Buffer.from((shot.value||shot).data,'base64'));
 assert.deepEqual(errors,[]);const result={url,realReports:count,commandWithObservedData:true,errors};fs.writeFileSync(path.join(folder,'browser-social-real.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}
main().catch(error=>{console.error(error);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close({silent:true});});
