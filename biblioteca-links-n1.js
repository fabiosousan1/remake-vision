const KEY='n1-links', $=id=>document.getElementById(id);
let items=[],previousLinks='[]';try{previousLinks=localStorage.getItem(KEY)||'[]';}catch{}
const valid=value=>{try{return ['https:','http:'].includes(new URL(value).protocol);}catch{return false;}};
function normalizedReference(value){
 const row=typeof value==='string'?{url:value}:value;if(!row||!valid(row.url))return null;
 try {const identified=N1Platforms.identify(row.url,N1Platforms.formats.includes(row.format)?row.format:'Auto',N1Platforms.goals.includes(row.goal)?row.goal:'Alcance / viral');return {...row,...identified,category:typeof row.category==='string'?row.category:identified.platform};}
 catch {return {...row,category:typeof row.category==='string'?row.category:'Inspiração',platform:'Consulta manual',format:'Auto',goal:'Alcance / viral',supported:false};}
}
const referenceIdentity=row=>row.code&&row.supported!==false?row.platform+':'+row.code:row.url;
try {const data=JSON.parse(previousLinks);if(Array.isArray(data)){const unique=new Map();for(const value of data){const row=normalizedReference(value);if(row&&!unique.has(referenceIdentity(row)))unique.set(referenceIdentity(row),row);}items=[...unique.values()];}}catch{}
function message(text){$('notice').textContent=text;}
function save(){try{if(!localStorage.getItem(KEY+'-before-social-v1'))localStorage.setItem(KEY+'-before-social-v1',previousLinks);localStorage.setItem(KEY,JSON.stringify(items));}catch{message('Não foi possível salvar neste navegador.');}render();window.dispatchEvent(new Event('n1-links-change'));}
function addReference(value,saveNow=true){const row=normalizedReference(value);if(!row||items.some(existing=>referenceIdentity(existing)===referenceIdentity(row)))return false;items.unshift(row);if(saveNow)save();return true;}
function render(){
 const query=$('search').value.toLowerCase(),category=$('filter').value,goal=$('filter-goal').value,format=$('filter-format').value;
 const visible=items.filter(row=>(!category||[row.category,row.platform].includes(category))&&(!goal||row.goal===goal)&&(!format||row.format===format)&&[row.url,row.category,row.goal,row.format,row.title||'',row.code||''].join(' ').toLowerCase().includes(query));
 $('total').textContent=items.length;$('categories').textContent=new Set(items.map(row=>row.platform||row.category)).size;
 const root=$('items');root.replaceChildren();
 if(!visible.length){const empty=document.createElement('div');empty.className='empty';empty.innerHTML='<h3>Sua biblioteca de referências</h3><p>Adicione links individuais ou busque referências pelo nicho.</p>';root.append(empty);return;}
 for(const row of visible){
  const card=document.createElement('article');card.className='card';card.dataset.linkCode=row.code||'';
  const top=document.createElement('div');top.className='card-top';const tag=document.createElement('span');tag.className='category';tag.textContent=row.platform||row.category;
  const remove=document.createElement('button');remove.type='button';remove.className='delete';remove.textContent='Excluir';remove.onclick=()=>{if(confirm('Excluir esta referência?')){items=items.filter(value=>value!==row);save();}};top.append(tag,remove);
  const title=document.createElement('strong');title.className='domain';title.textContent=(row.title&&!/^(?:ig|yt|tt)-[a-z0-9_-]{6,}$/i.test(row.title)?row.title:(row.platform||'Referência')+' · '+(row.format||'Link'));
  const link=document.createElement('div');link.className='link';link.textContent=row.url;
  const controls=document.createElement('div');controls.className='reference-options';
  for(const [field,label,values] of [['format','Formato',N1Platforms.formats],['goal','Objetivo',N1Platforms.goals]]){
   const wrapper=document.createElement('label');wrapper.textContent=label;const select=document.createElement('select');values.forEach(value=>select.add(new Option(value,value)));select.value=row[field];select.onchange=()=>{row[field]=select.value;save();};wrapper.append(select);controls.append(wrapper);
  }
  const open=document.createElement('a');open.className='open';open.target='_blank';open.rel='noopener noreferrer';open.href=row.url;open.textContent='Abrir referência ↗';
  const analyze=document.createElement('button');analyze.type='button';analyze.className='secondary';analyze.textContent='Captar e analisar';analyze.disabled=!row.supported;analyze.onclick=()=>window.N1Capture?.analyze([row]);
  const command=document.createElement('button');command.type='button';command.className='secondary';command.textContent='Gerar comando deste link';command.onclick=()=>window.N1Capture?.command([row]);
  card.append(top,title,link,controls,open,analyze,command);root.append(card);
 }
}
let selectedPlatform='Instagram';
function platformOf(raw){try{return N1Platforms.identify(raw).platform;}catch{return null;}}
document.querySelectorAll('[data-platform]').forEach(button=>button.onclick=()=>{selectedPlatform=button.dataset.platform;document.querySelectorAll('[data-platform]').forEach(other=>other.setAttribute('aria-pressed',String(other===button)));$('url').placeholder='Cole o link individual do '+selectedPlatform;$('url').focus();});
$('form').onsubmit=event=>{
 event.preventDefault();let row;try{row=N1Platforms.identify($('url').value.trim(),$('link-format').value,$('link-goal').value);}catch(error){return message(error.message);}
 if(row.platform!==selectedPlatform)return message('Cole um link válido de '+selectedPlatform+'.');
 if(!addReference({...row,category:row.platform}))return message('Este conteúdo já está na biblioteca, mesmo que o link tenha parâmetros diferentes.');
 $('url').value='';message('Referência de '+row.platform+' salva.');
};
$('links-batch-add').onclick=()=>{
 const urls=($('links-batch').value.match(/https?:\/\/[^\s<>"']+/g)||[]).map(value=>value.replace(/[),.;]+$/,''));
 if(!urls.length)return message('Cole links individuais, um por linha.');if(urls.length>30)return message('Cadastre até 30 links por lote.');
 let added=0,duplicates=0;const errors=[];
 for(const url of urls){try{const row=N1Platforms.identify(url,$('link-format').value,$('link-goal').value);if(addReference({...row,category:row.platform},false))added++;else duplicates++;}catch(error){errors.push(error.message);}}
 if(added)save();message(added+' referência(s) cadastrada(s); '+duplicates+' repetida(s); '+errors.length+' inválida(s). '+(errors[0]||''));
 if(!errors.length)$('links-batch').value='';
};
for(const id of ['filter','filter-goal','filter-format'])$(id).onchange=render;$('search').oninput=render;
async function download(name,content,type){
 const blob=new Blob([content],{type});
 if(typeof window.showSaveFilePicker==='function'){
  try{const ext=name.endsWith('.json')?'.json':'.txt',mime=ext==='.json'?'application/json':'text/plain';const handle=await window.showSaveFilePicker({suggestedName:name,types:[{description:ext==='.json'?'Backup de referências':'Lista ou comando',accept:{[mime]:[ext]}}]});const writable=await handle.createWritable();await writable.write(blob);await writable.close();message('Arquivo salvo na pasta escolhida.');return;}
  catch(error){if(error.name==='AbortError'){message('Salvamento cancelado.');return;}if(!['SecurityError','NotSupportedError'].includes(error.name)){message('Não foi possível salvar: '+error.message);return;}}
 }
 const url=URL.createObjectURL(blob),anchor=document.createElement('a');anchor.href=url;anchor.download=name;document.body.appendChild(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);message('Download solicitado. Confira a pasta de downloads.');
}
$('export').onclick=()=>download('remake-vision-referencias.txt',items.map(row=>row.url).join('\n'),'text/plain;charset=utf-8');
$('backup').onclick=()=>download('remake-vision-backup.json',JSON.stringify(items,null,2),'application/json');
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(items.map(row=>row.url).join('\n'));message('Links copiados! Abra o Google Docs e cole.');}catch{message('Não foi possível copiar. Selecione os links manualmente.');}};
$('import').onclick=()=>$('file').click();
$('file').onchange=async event=>{
 const file=event.target.files[0];if(!file)return;
 if(file.size>2*1024*1024){message('O backup deve ter até 2 MB.');event.target.value='';return;}
 try {const data=JSON.parse(await file.text());if(!Array.isArray(data))throw Error();let count=0;for(const value of data)if(addReference(value,false))count++;save();message(count+' referências importadas.');}
 catch{message('O backup não é válido.');}event.target.value='';
};
render();
