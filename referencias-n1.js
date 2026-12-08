(() => {
let referenceURL, galleryURLs=[], localRows=[], localNotice='', renderVersion=0;
const goals=['Alcance / viral','Autoridade','Engajamento','Vendas','Geral'];
const CATEGORY_KEY='n1-reel-categories-v1';
let categoryOverrides={};
try {const saved=JSON.parse(localStorage.getItem(CATEGORY_KEY)||'{}');if(saved&&typeof saved==='object'&&!Array.isArray(saved))categoryOverrides=saved;} catch {}
const rowKey=row=>(row.file?'browser-':'local-')+row.id;
const feedback=text=>{ $('example-message').textContent=text; $('reels-library-status').textContent=text; };
function showReference(file){
  if(referenceURL)URL.revokeObjectURL(referenceURL);
  const video=$('reference-preview');video.pause();video.removeAttribute('src');video.load();video.hidden=!file;
  if(file){referenceURL=URL.createObjectURL(file);video.src=referenceURL;}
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
  video.controls=true;video.playsInline=true;video.preload='metadata';video.muted=true;
  video.setAttribute('aria-label','Prévia de '+(row.title||row.file?.name||row.name));
  if(row.file){const url=URL.createObjectURL(row.file);galleryURLs.push(url);video.src=url;}
  else {video.crossOrigin='anonymous';video.src=BRIDGE_URL+row.url;card.dataset.localReference=row.id;}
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
  card.append(video,title,label,category,button);return card;
}
async function renderExamples(){
  const version=++renderVersion;
  const stored=await libraryStore('readonly',store=>store.getAll()).catch(()=>[]);
  if(version!==renderVersion)return;
  const rows=[...localRows,...stored.filter(row=>row&&row.file instanceof Blob&&typeof row.goal==='string')].map(row=>({...row,goal:goals.includes(categoryOverrides[rowKey(row)])?categoryOverrides[rowKey(row)]:row.goal}));
  galleryURLs.forEach(url=>URL.revokeObjectURL(url));galleryURLs=[];
  const root=$('example-gallery');root.replaceChildren();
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
    for(const goal of format==='Carrosséis'?['Engajamento','Autoridade','Salvamento','Compartilhamento','Vendas']:['Compartilhamento','Engajamento','Vendas']){
      const title=document.createElement('h3');title.textContent=format+' para '+goal.toLowerCase();
      const note=document.createElement('small');note.textContent='Seção reservada para referências. Importação e edição deste formato em desenvolvimento.';root.append(title,note);
    }
    $('reels-library-status').textContent='';
  }
}
async function refreshLocal(){
  const button=$('reels-refresh');button.disabled=true;
  try {
    const result=await bridgeRequest('/reference-library');
    localRows=(result.videos||[]).filter(row=>/^[0-9a-f]{64}$/.test(row.id)&&row.url==='/reference-library/'+row.id+'.mp4'&&goals.includes(row.goal));
    localNotice=localRows.length?'Arquivos originais preservados.':'Coloque os MP4 em Downloads/videos de referencias ou importe abaixo.';
  } catch(error){localNotice='Abra a Ponte N1 atualizada para ver os vídeos do computador.';}
  finally {button.disabled=false;await renderExamples();}
}
$('reels-refresh').onclick=refreshLocal;
$('example-videos').onchange=async()=>{
  try {
    for(const file of $('example-videos').files){
      if(!file.size||file.size>250*1024*1024||!file.name.toLowerCase().endsWith('.mp4'))throw Error('Importe somente MP4 de até 250 MB.');
      await libraryStore('readwrite',store=>store.add({file,goal:$('example-goal').value}));
    }
    $('example-videos').value='';await renderExamples();feedback('Referências salvas neste navegador.');
  } catch(error){feedback('Não foi possível salvar: '+error.message);}
};
$('example-filter').onchange=()=>renderExamples().catch(error=>feedback(error.message));
renderExamples().catch(error=>feedback(error.message));
refreshLocal().catch(error=>feedback(error.message));
})();
