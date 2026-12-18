(() => {
let referenceURL, galleryURLs=[], localRows=[], localNotice='', renderVersion=0;
const lazyObserver=typeof IntersectionObserver==='function'?new IntersectionObserver(entries=>{for(const entry of entries){if(!entry.isIntersecting)continue;const video=entry.target;if(video.dataset.source){video.preload='metadata';video.src=video.dataset.source;delete video.dataset.source;}lazyObserver.unobserve(video);}},{rootMargin:'160px'}):null;
const goals=['Alcance / viral','Autoridade','Engajamento','Vendas','Geral'];
const CATEGORY_KEY='n1-reel-categories-v1';
let categoryOverrides={};
try {const saved=JSON.parse(localStorage.getItem(CATEGORY_KEY)||'{}');if(saved&&typeof saved==='object'&&!Array.isArray(saved))categoryOverrides=saved;} catch {}
const rowKey=row=>(row.file?'browser-':'local-')+row.id;
let aliases={};
const isHash=value=>typeof value==='string'&&/^[0-9a-f]{64}$/.test(value);
function identity(hash){const seen=new Set();while(aliases[hash]&&!seen.has(hash)){seen.add(hash);hash=aliases[hash];}return hash;}
async function fileHash(file){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer())),byte=>byte.toString(16).padStart(2,'0')).join('');}
const feedback=text=>{ $('example-message').textContent=text; $('reels-library-status').textContent=text; };
function enableReferenceAudio(video){
  video.defaultMuted=false;video.muted=false;video.volume=1;
}
// O evento play não propaga; captura permite pausar também bruto e resultado.
document.addEventListener('play',event=>{
  const current=event.target;
  if(current.tagName!=='VIDEO')return;
  for(const other of document.querySelectorAll('video'))if(other!==current&&!other.paused)other.pause();
},true);
function showReference(file){
  if(referenceURL)URL.revokeObjectURL(referenceURL);
  const video=$('reference-preview');video.pause();video.removeAttribute('src');video.load();video.hidden=!file;
  if(file){enableReferenceAudio(video);referenceURL=URL.createObjectURL(file);video.src=referenceURL;}
  window.dispatchEvent(new Event('n1-reference-change'));
}
$('edit-reference').onchange=()=>showReference($('edit-reference').files[0]);
$('edit-reference-clear').onclick=()=>{$('edit-reference').value='';showReference(null);};
const libraryDB=new Promise((resolve,reject)=>{
  const request=indexedDB.open('remake-reference-library',1);
  request.onupgradeneeded=()=>request.result.createObjectStore('videos',{keyPath:'id',autoIncrement:true});
  request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error);
});
async function libraryStore(mode,fn){
  const db=await libraryDB;
  return new Promise((resolve,reject)=>{
    const tx=db.transaction('videos',mode),request=fn(tx.objectStore('videos'));
    tx.oncomplete=()=>resolve(request.result);tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error);
  });
}
async function storedReferences(){
  const rows=await libraryStore('readonly',store=>store.getAll()).catch(()=>[]);
  const valid=rows.filter(row=>row&&row.file instanceof Blob&&typeof row.goal==='string');
  for(const row of valid){
    if(!isHash(row.sha256)){
      row.sha256=await fileHash(row.file);
      await libraryStore('readwrite',store=>store.put(row)).catch(()=>{});
    }
  }
  return valid;
}
function uniqueReferences(rows){
  const unique=new Map();
  for(const row of rows){
    const hash=row.sha256||row.id,key=identity(hash),old=unique.get(key);
    const candidate={...row,categoryKeys:[rowKey(row)]};
    if(!old){unique.set(key,candidate);continue;}
    const rank=item=>(item.sha256||item.id)===key?2:0;
    const winner=rank(candidate)>rank(old)?candidate:old;
    winner.categoryKeys=[...new Set([...winner.categoryKeys,...old.categoryKeys,...candidate.categoryKeys])];
    unique.set(key,winner);
  }
  return [...unique.values()].map(row=>({...row,goal:row.categoryKeys.map(key=>categoryOverrides[key]).find(value=>goals.includes(value))||row.goal}));
}
async function selectReference(row,button){
  button.disabled=true;
  try {
    let file=row.file;
    if(!file){
      const response=await fetch(BRIDGE_URL+row.url);
      if(!response.ok)throw Error('Não foi possível abrir este vídeo. Atualize a lista.');
      file=new File([await response.blob()],row.name,{type:'video/mp4'});
    }
    if(file.size>250*1024*1024)throw Error('Cada referência deve ter até 250 MB.');
    const transfer=new DataTransfer();
    for(const existing of $('edit-reference').files)if(existing.name!==file.name||existing.size!==file.size)transfer.items.add(existing);
    if(transfer.items.length>=10)throw Error('Limite de 10 referências. Limpe a seleção para trocar.');
    transfer.items.add(file);$('edit-reference').files=transfer.files;showReference(file);
    button.textContent='Referência selecionada';feedback('Referência adicionada: '+file.name);
    $('reference-preview').scrollIntoView({block:'nearest',behavior:'smooth'});
  } catch(error){feedback(error.message);} finally {button.disabled=false;}
}
function cardFor(row){
  const card=document.createElement('article'),video=document.createElement('video');
  card.className='reel-card';
  card.dataset.referenceKey=identity(row.sha256||row.id);
  video.controls=true;video.playsInline=true;video.preload='none';enableReferenceAudio(video);
  video.setAttribute('aria-label','Prévia de '+(row.title||row.file?.name||row.name));
  if(row.file){const url=URL.createObjectURL(row.file);galleryURLs.push(url);video.dataset.source=url;}
  else {video.crossOrigin='anonymous';video.dataset.source=BRIDGE_URL+row.url;card.dataset.localReference=row.id;}
  if(lazyObserver)lazyObserver.observe(video);else {video.src=video.dataset.source;delete video.dataset.source;}
  video.addEventListener('loadeddata',()=>{if(video.poster)return;try{const canvas=document.createElement('canvas');canvas.width=180;canvas.height=320;canvas.getContext('2d').drawImage(video,0,0,180,320);video.poster=canvas.toDataURL('image/jpeg',.7);}catch{}},{once:true});
  const title=document.createElement('strong');title.textContent=row.title||row.file?.name||row.name;title.title=row.file?.name||row.name;
  const label=document.createElement('small');label.textContent=row.goal+' · '+(row.file?'Neste navegador':'No computador');
  const category=document.createElement('label');category.className='reel-category';category.textContent='Categoria deste Reel';
  const select=document.createElement('select');select.dataset.reelCategory='true';
  goals.forEach(goal=>select.add(new Option(goal==='Geral'?'Outras referências':goal,goal)));select.value=row.goal;
  select.onchange=async()=>{
    try {
      const updated={...categoryOverrides,[rowKey(row)]:select.value};
      localStorage.setItem(CATEGORY_KEY,JSON.stringify(updated));categoryOverrides=updated;
      await renderExamples();feedback('Categoria atualizada para '+select.value+'.');
    } catch(error){feedback('Não foi possível salvar a categoria: '+error.message);}
  };
  category.append(select);
  const button=document.createElement('button');button.type='button';button.className='secondary';
  button.textContent='Adicionar referência';button.dataset.reference='true';button.onclick=()=>selectReference(row,button);
  const fallback=document.createElement('p');fallback.hidden=true;fallback.className='media-error';fallback.textContent='Prévia indisponível. Atualize a lista ou selecione outro arquivo.';video.addEventListener('error',()=>{fallback.hidden=false;button.disabled=true;});card.append(video,fallback,title,label,category,button);return card;
}
function renderSocialLinks(root,format){
  const links=typeof items==='undefined'?[]:items.filter(row=>row.format===format&&!localRows.some(local=>local.format===format&&local.source_url===row.url));
  if(!links.length){const note=document.createElement('p');note.className='muted';note.textContent='Salve links de '+format+' na aba Captação de referências. Selecione o formato e o objetivo para organizá-los aqui.';root.append(note);return;}
  for(const goal of goals.filter(value=>value!=='Geral')){
    const group=links.filter(row=>row.goal===goal);if(!group.length)continue;
    const heading=document.createElement('h3');heading.textContent=format+' para '+goal.toLowerCase();root.append(heading);
    const cards=document.createElement('div');cards.className='cards';
    for(const row of group){
      const card=document.createElement('article');card.className='card reference-link-card';
      const title=document.createElement('strong');title.textContent=row.title||row.code||row.platform;
      const source=document.createElement('small');source.textContent=row.platform+' · '+goal;
      const open=document.createElement('a');open.className='open';open.href=row.url;open.target='_blank';open.rel='noopener noreferrer';open.textContent='Abrir '+format+' na plataforma ↗';
      const command=document.createElement('button');command.type='button';command.className='secondary';command.textContent='Gerar comando de análise';command.onclick=()=>{document.querySelector('[data-view="library"]').click();window.N1Capture?.command([row]);};
      card.append(title,source,open,command);cards.append(card);
    }root.append(cards);
  }
}
async function renderExamples(){
  const version=++renderVersion;
  const stored=await storedReferences();
  if(version!==renderVersion)return;
  const rows=uniqueReferences([...localRows.filter(row=>!row.format||['Reels','Vídeo'].includes(row.format)),...stored]);
  galleryURLs.forEach(url=>URL.revokeObjectURL(url));galleryURLs=[];
  const root=$('example-gallery');for(const video of root.querySelectorAll('video'))video.pause();root.replaceChildren();
  if($('example-filter').value==='Reels'){
    for(const goal of goals){
      const heading=document.createElement('h3');heading.textContent=goal==='Geral'?'Outras referências de Reels':goal==='Alcance / viral'?'Reels para referência viral':'Reels para '+goal.toLowerCase();
      const lane=document.createElement('div');lane.className='reels-lane';
      lane.setAttribute('aria-label',heading.textContent);
      const nav=document.createElement('div');nav.className='reels-nav';
      for(const [direction,text] of [[-1,'‹ Anterior'],[1,'Mais exemplos ›']]){
        const button=document.createElement('button');button.type='button';button.className='secondary';button.textContent=text;
        button.onclick=()=>lane.scrollBy({left:direction*lane.clientWidth,behavior:'smooth'});nav.append(button);
      }
      const group=rows.filter(row=>row.goal===goal);
      if(!group.length){const empty=document.createElement('small');empty.textContent='Nenhuma referência com este objetivo. Importe um MP4 para adicionar.';lane.append(empty);}
      group.forEach(row=>lane.append(cardFor(row)));root.append(heading,nav,lane);
    }
    $('reels-library-status').textContent=rows.length+' vídeo(s) de referência disponível(is). '+localNotice;
  } else {
    const format=$('example-filter').value;
    const heading=document.createElement('h2');heading.textContent=format;root.append(heading);
    for(const goal of goals){const media=localRows.filter(row=>row.format===format&&row.goal===goal);if(!media.length)continue;const title=document.createElement('h3');title.textContent=format+' para '+goal.toLowerCase();const lane=document.createElement('div');lane.className='reels-lane';media.forEach(row=>lane.append(cardFor(row)));root.append(title,lane);}
    renderSocialLinks(root,format);
    $('reels-library-status').textContent='';
  }
}
async function refreshLocal(){
  const button=$('reels-refresh');button.disabled=true;
  try {
    const result=await bridgeRequest('/reference-library');
    aliases=Object.fromEntries(Object.entries(result.duplicates||{}).filter(([key,value])=>isHash(key)&&isHash(value)));
    localRows=(result.videos||[]).filter(row=>/^[0-9a-f]{64}$/.test(row.id)&&row.url==='/reference-library/'+row.id+'.mp4'&&goals.includes(row.goal));
    localNotice=localRows.length?'Arquivos originais preservados.':'Coloque os MP4 em Downloads/videos de referencias ou importe abaixo.';
  } catch(error){localNotice='Abra a Ponte N1 atualizada para ver os vídeos do computador.';}
  finally {button.disabled=false;await renderExamples();}
}
$('reels-refresh').onclick=refreshLocal;
$('example-videos').onchange=async()=>{
  try {
    const stored=await storedReferences(),known=new Set([...localRows,...stored].map(row=>identity(row.sha256||row.id)));
    let added=0,duplicates=0;
    for(const file of $('example-videos').files){
      if(!file.size||file.size>250*1024*1024||!file.name.toLowerCase().endsWith('.mp4'))throw Error('Importe somente MP4 de até 250 MB.');
      const sha256=await fileHash(file),key=identity(sha256);
      if(known.has(key)){duplicates++;continue;}
      await libraryStore('readwrite',store=>store.add({file,sha256,goal:$('example-goal').value}));known.add(key);added++;
    }
    $('example-videos').value='';await renderExamples();feedback((added?'Referências salvas neste navegador. ':'Referências já disponíveis. ')+added+' adicionada(s); '+duplicates+' repetida(s) ignorada(s).');
  } catch(error){feedback('Não foi possível salvar: '+error.message);}
};
$('example-filter').onchange=()=>renderExamples().catch(error=>feedback(error.message));
window.addEventListener('n1-links-change',()=>{if($('example-filter').value!=='Reels')renderExamples().catch(error=>feedback(error.message));});
renderExamples().catch(error=>feedback(error.message));
refreshLocal().catch(error=>feedback(error.message));
})();
