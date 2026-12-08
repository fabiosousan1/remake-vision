const {openBrowser}=require('../ponte-windows/remotion/node_modules/@remotion/renderer');
const http=require('node:http'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const folder=path.resolve('.artifacts/modelo-profissional');
const data=fs.readFileSync(path.join(folder,'preview.mp4'));
const server=http.createServer((req,res)=>{
 if(req.url==='/preview.mp4'){
  const match=/bytes=(\d+)-(\d*)/.exec(req.headers.range||'');
  const start=match?Number(match[1]):0,end=match&&match[2]?Math.min(Number(match[2]),data.length-1):data.length-1;
  res.writeHead(match?206:200,{'Content-Type':'video/mp4','Content-Length':end-start+1,'Accept-Ranges':'bytes',...(match?{'Content-Range':`bytes ${start}-${end}/${data.length}`}:{})});return res.end(data.subarray(start,end+1));
 }
 res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});
 res.end('<video controls muted src="/preview.mp4" style="height:95vh;background:#111"></video>');
});
let browser;
async function main(){
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 browser=await openBrowser('chrome',{browserExecutable:'C:/Program Files/Google/Chrome/Application/chrome.exe',logLevel:'error'});
 const page=await browser.newPage({context:{},logLevel:'error',indent:false,pageIndex:0,onBrowserLog:null});
 await page.setViewport({width:700,height:1050,deviceScaleFactor:1});
 await page.goto({url:`http://127.0.0.1:${server.address().port}/`,timeout:30000});
 await page.evaluate(async()=>{const video=document.querySelector('video');await video.play();});
 const started=Date.now();
 while(await page.evaluate(()=>document.querySelector('video').currentTime)<2){
  if(Date.now()-started>20000)throw Error('Vídeo não avançou');
  await new Promise(resolve=>setTimeout(resolve,200));
 }
 const result=await page.evaluate(()=>{const v=document.querySelector('video');v.pause();return {duration:v.duration,width:v.videoWidth,height:v.videoHeight,time:v.currentTime,error:v.error?.message||null};});
 assert.equal(result.width,540);assert.equal(result.height,960);assert.ok(Math.abs(result.duration-12)<.1);assert.equal(result.error,null);
 const screenshot=await page._client().send('Page.captureScreenshot',{format:'png'});
 fs.writeFileSync(path.join(folder,'playback.png'),Buffer.from((screenshot.value||screenshot).data,'base64'));
 fs.writeFileSync(path.join(folder,'playback.json'),JSON.stringify(result,null,2));
 console.log(JSON.stringify(result));
}
main().catch(err=>{console.error(err);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close({silent:true});server.close();});
