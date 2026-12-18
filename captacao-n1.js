(()=>{
let pollTimer,working=false,lastState;
const safe=text=>/[A-Za-z]:[\\/]|Traceback|subprocess|returned non-zero/i.test(String(text))?'Não foi possível concluir. Confira o link e tente novamente.':String(text||'');
const status=text=>$('capture-status').textContent=safe(text);
function reportText(report){const ref=report.reference||{},meta=report.metadata||{};return [ref.platform&&'Plataforma: '+ref.platform,ref.format&&'Formato: '+ref.format,ref.goal&&'Objetivo: '+ref.goal,meta.title&&'Título: '+meta.title,Number.isFinite(meta.duration)&&'Duração informada: '+meta.duration+' segundos',Array.isArray(report.observations)&&'Mídias observadas: '+report.observations.length,'A análise técnica não comprova viralidade, engajamento ou direitos de uso. Métricas ausentes não são estimadas.'].filter(Boolean).join('\n');}
function showCommand(text){$('reference-command').value=text;$('reference-command').scrollIntoView({block:'nearest',behavior:'smooth'});}
function command(rows=items){showCommand(N1Platforms.command(rows));status('Comando gerado para '+rows.length+' referência(s).');}
function renderState(state){
 let changed=false;
 for(const row of state.items||[]){
  const resolved=row.report?.reference;if(row.status!=='completed'||!resolved)continue;
  const saved=items.find(item=>item.url===row.reference.url);
  const nextFormat=saved&&N1Platforms.formats.includes(resolved.format)?resolved.format:saved?.format;
  if(saved&&(saved.url!==resolved.url||(saved.format==='Auto'&&nextFormat!=='Auto'))){Object.assign(saved,{url:resolved.url,code:resolved.code,platform:resolved.platform,format:nextFormat});changed=true;}
 }
 if(changed){const unique=new Map();for(const row of items)if(!unique.has(referenceIdentity(row)))unique.set(referenceIdentity(row),row);items=[...unique.values()];save();}
 lastState=state;working=Boolean(state.running);for(const id of ['capture-analyze','capture-search-youtube'])$(id).disabled=working;
 status(state.error|| (working?'Processando referências: '+(state.done||0)+'/'+(state.total||0):state.finished?'Concluído: '+(state.done||0)+'/'+(state.total||0)+'. Confira o resultado de cada link.':'Escolha links ou faça uma busca por nicho.'));
 const root=$('capture-results');root.replaceChildren();
 for(const row of state.items||[]){
  const card=document.createElement('article');card.className='card';const title=document.createElement('strong');title.textContent=row.reference.code+' · '+row.reference.platform;
  const progress=document.createElement('p');progress.className='muted';progress.textContent=({queued:'Na fila',running:'Analisando',completed:'Análise técnica disponível',unavailable:'Não foi possível acessar'})[row.status]||row.status;
  card.append(title,progress);
  if(row.error){const error=document.createElement('p');error.textContent=safe(row.error);card.append(error);const fallback=document.createElement('small');fallback.textContent=row.fallback;card.append(fallback);}
  const open=document.createElement('a');open.href=row.reference.url;open.target='_blank';open.rel='noopener noreferrer';open.className='open';open.textContent='Abrir publicação original ↗';card.append(open);
  if(row.report){
   const details=document.createElement('details'),summary=document.createElement('summary'),data=document.createElement('p');summary.textContent='Ver dados e observações da análise';data.textContent=reportText(row.report);details.append(summary,data);card.append(details);
   const button=document.createElement('button');button.type='button';button.className='secondary';button.textContent='Gerar comando com esta análise';button.onclick=()=>showCommand(N1Platforms.command([row.reference])+'\n\nOBSERVAÇÕES DA REFERÊNCIA:\n'+reportText(row.report));card.append(button);
  }root.append(card);
 }
 for(const row of [...(state.results||[])].sort((first,second)=>(second.views??-1)-(first.views??-1))){
  const card=document.createElement('article');card.className='card';const title=document.createElement('strong');title.textContent=row.title||row.code;
  const info=document.createElement('p');info.className='muted';info.textContent=(row.views===null||row.views===undefined?'Visualizações não informadas':row.views+' visualizações informadas pela fonte')+' · Viralidade não verificada'+(row.duration>300?' · Mais de 5 min: análise automática exige um trecho menor.':'');
  const theme=document.createElement('small');theme.textContent=row.theme||'Candidato encontrado por pesquisa pública';
  const open=document.createElement('a');open.href=row.url;open.target='_blank';open.rel='noopener noreferrer';open.textContent='Abrir no YouTube ↗';
  const add=document.createElement('button');add.type='button';add.className='secondary';add.textContent='Adicionar à biblioteca';add.onclick=()=>{const goal=$('discovery-goal').value;status(addReference({...row,goal,category:row.platform})?'Referência adicionada à biblioteca. Confirme o formato no cartão.':'Referência já cadastrada.');};
  card.append(title,theme,info,open,add);root.append(card);
 }
}
async function poll(){
 clearTimeout(pollTimer);try{const state=await bridgeRequest('/reference-jobs');renderState(state);if(state.running)pollTimer=setTimeout(poll,2500);}catch(error){working=false;for(const id of ['capture-analyze','capture-search-youtube'])$(id).disabled=false;status('Abra a Ponte N1 atualizada para captar e analisar. Os links e comandos continuam disponíveis. '+error.message);}
}
async function start(payload){
 if(working)return status('Aguarde a busca ou análise em andamento.');
 try{working=true;status('Iniciando...');await bridgeRequest('/reference-jobs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});await poll();}
 catch(error){working=false;status(error.message);}
}
function analyze(rows=items){
 const supported=rows.filter(row=>row.supported!==false);if(!supported.length)return status('Cadastre links de Instagram, TikTok, Pinterest ou YouTube.');
 if(supported.length>30)return status('Selecione até 30 referências por lote.');
 return start({mode:'analyze',items:supported.map(row=>({url:row.url,format:row.format||'Auto',goal:row.goal||N1Platforms.goals[0]}))});
}
function discovery(){return N1Platforms.searchLinks($('discovery-niche').value,$('discovery-format').value,$('discovery-goal').value,$('discovery-audience').value);}
$('capture-search').onclick=()=>{
 try{const result=discovery(),root=$('discovery-links');root.replaceChildren();for(const row of result.links){const link=document.createElement('a');link.className='secondary';link.href=row.url;link.target='_blank';link.rel='noopener noreferrer';link.textContent='Pesquisar no '+row.platform;root.append(link);}status('Buscas preparadas para o nicho. Selecione publicações individuais para analisar.');}catch(error){status(error.message);}
};
const themes=['marketing digital e inteligência artificial','edição de vídeos e criação de conteúdo','vendas de cursos e mentorias'];
for(const button of document.querySelectorAll('[data-discovery-theme]'))button.onclick=()=>{$('discovery-niche').value=button.dataset.discoveryTheme==='all'?'marketing digital, inteligência artificial, edição de vídeos, cursos e mentorias':themes[Number(button.dataset.discoveryTheme)];$('capture-search').click();};
$('capture-search-youtube').onclick=()=>{try{const niche=$('discovery-niche').value;const queries=niche==='marketing digital, inteligência artificial, edição de vídeos, cursos e mentorias'?themes.map(theme=>N1Platforms.searchLinks(theme,$('discovery-format').value,$('discovery-goal').value,$('discovery-audience').value).query):[discovery().query];return start({mode:'search',queries});}catch(error){status(error.message);}};
$('capture-discovery-command').onclick=()=>{try{showCommand(N1Platforms.discoveryCommand($('discovery-niche').value,$('discovery-format').value,$('discovery-goal').value,$('discovery-audience').value));}catch(error){status(error.message);}};
$('capture-analyze').onclick=()=>analyze();$('capture-command').onclick=()=>command();
$('capture-command-copy').onclick=async()=>{if(!$('reference-command').value)command();try{await navigator.clipboard.writeText($('reference-command').value);status('Comando copiado.');}catch{status('Selecione e copie o comando no campo abaixo.');}};
$('capture-command-save').onclick=()=>{if(!$('reference-command').value)command();return download('comando-referencias-n1.txt',$('reference-command').value,'text/plain;charset=utf-8');};
$('capture-report-save').onclick=()=>download('analise-referencias-n1.json',JSON.stringify(lastState||{},null,2),'application/json');
$('capture-curated').onclick=async()=>{
 if(working)return status('Aguarde a busca ou análise em andamento.');
 try{const response=await fetch('referencias-pesquisadas-n1.json?v=20261207-sociais1',{cache:'no-store'});if(!response.ok)throw Error('A seleção não pôde ser carregada.');const data=await response.json();renderState({running:false,finished:true,done:data.results.length,total:data.results.length,results:data.results});status('Seleção pesquisada dos três temas: candidatos do YouTube, com métricas da consulta e sem viralidade verificada. Nas outras redes, use as buscas preparadas.');}catch(error){status(error.message);}
};
function useText(text){document.querySelector('[data-view="library"]').click();showCommand(text);status('Comando recebido para pesquisa/análise. Cadastre os links ou use as buscas. O editor de MP4 usa um plano separado de ajustes.');}
window.N1Capture={analyze,command,useText};poll();
})();
