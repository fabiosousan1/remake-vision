import {bundle} from '@remotion/bundler';
import {selectComposition,renderMedia} from '@remotion/renderer';
import {readFile,mkdtemp,copyFile,rm,cp} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {resolve,join,dirname,basename} from 'node:path';
import {fileURLToPath} from 'node:url';
import {existsSync} from 'node:fs';
const [input,plan,output]=process.argv.slice(2);
if(!input||!plan||!output)throw Error('Usage: node render.mjs input.mp4 plan.json output.mp4');
const props=JSON.parse(await readFile(plan,'utf8'));
if(!Number.isFinite(props.duration)||props.duration<=0||!Array.isArray(props.words))throw Error('Invalid plan');
const tmp=await mkdtemp(join(tmpdir(),'remake-vision-'));
let serveUrl;
const root=dirname(fileURLToPath(import.meta.url));
async function removeTemporary(path,prefix){
 const absolute=resolve(path);
 if(dirname(absolute)!==resolve(tmpdir())||!basename(absolute).startsWith(prefix))throw Error('Diretorio temporario inesperado: '+absolute);
 await rm(absolute,{recursive:true,force:true});
}
const compositionId=props.compositionId||'RemakeVision';
if(!['VISIONPro','RemakeVision','N1Professional'].includes(compositionId))throw Error('Composicao desconhecida');
const renderScale=Number(props.renderScale||1);
if(![.5,1].includes(renderScale))throw Error('Escala de render invalida');
const browserExecutable=process.env.REMOTION_BROWSER_EXECUTABLE||[
 join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),
 join(process.env['ProgramFiles(x86)']||'C:/Program Files (x86)','Microsoft/Edge/Application/msedge.exe')
].find(path=>existsSync(path))||null;
try{
 await copyFile(resolve(input),join(tmp,'input.mp4'));
 if(existsSync(join(root,'public/fonts')))await cp(join(root,'public/fonts'),join(tmp,'fonts'),{recursive:true});
 const inputProps={...props,source:'input.mp4'};
 console.log('Remotion: preparando composicao');
 serveUrl=await bundle({entryPoint:join(dirname(fileURLToPath(import.meta.url)),'src/index.jsx'),publicDir:tmp,enableCaching:false});
 console.log('Remotion: carregando navegador');
 const composition=await selectComposition({serveUrl,id:compositionId,inputProps,browserExecutable});
 let lastProgress=-1;
 await renderMedia({serveUrl,composition,inputProps,codec:'h264',pixelFormat:'yuv420p',colorSpace:'bt709',audioCodec:'aac',outputLocation:resolve(output),scale:renderScale,concurrency:compositionId==='VISIONPro'?2:1,browserExecutable,
  onProgress:({progress})=>{const percent=Math.floor(progress*10)*10;if(percent>lastProgress){lastProgress=percent;console.log('Remotion: '+percent+'%');if(compositionId==='VISIONPro')console.log('N1_PROGRESS '+JSON.stringify({phase:'compondo',percent}))}}});
}finally{await removeTemporary(tmp,'remake-vision-');if(serveUrl&& !serveUrl.startsWith('http'))await removeTemporary(serveUrl,'remotion-webpack-bundle-');}
