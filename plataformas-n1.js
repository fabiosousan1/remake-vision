(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.N1Platforms=api;})(typeof globalThis!=='undefined'?globalThis:this,()=>{
const goals=['Alcance / viral','Engajamento','Autoridade','Vendas'],formats=['Auto','Reels','Stories','Carrosséis','Vídeo'];
function identify(raw,format='Auto',goal='Alcance / viral'){
 if(typeof raw!=='string'||raw.length>2048)throw Error('Link inválido ou muito longo.');
 const u=new URL(raw.trim());if(u.protocol!=='https:'||u.username||u.password||(u.port&&u.port!=='443'))throw Error('Use um link HTTPS da publicação.');
 const host=u.hostname.toLowerCase(),path=u.pathname.replace(/\/+$/,''),query=u.searchParams;
 let platform,kind,key,url,short=false,m;
 if(['instagram.com','www.instagram.com','m.instagram.com'].includes(host)){
  platform='Instagram';m=path.match(/^\/(reel|reels|p|tv)\/([A-Za-z0-9_-]+)$/);const story=path.match(/^\/stories\/([A-Za-z0-9_.]+)\/([0-9]+)$/);
  if(m){kind=['reel','reels'].includes(m[1])?'Reels':m[1]==='p'?'Auto':'Vídeo';key=m[2];url='https://www.instagram.com/'+(['reel','reels'].includes(m[1])?'reel':m[1])+'/'+key+'/';}
  else if(story){kind='Stories';key=story[2];url='https://www.instagram.com'+path+'/';}
 }else if(['youtube.com','www.youtube.com','m.youtube.com','youtu.be','www.youtu.be'].includes(host)){
  platform='YouTube';kind='Vídeo';if(host.includes('youtu.be'))key=path.slice(1);else if(path==='/watch')key=query.get('v');else {m=path.match(/^\/(shorts|live)\/([A-Za-z0-9_-]{11})$/);if(m){key=m[2];kind=m[1]==='shorts'?'Reels':'Vídeo';}}
  if(key&&/^[A-Za-z0-9_-]{11}$/.test(key))url='https://www.youtube.com/watch?v='+key;
 }else if(['tiktok.com','www.tiktok.com','m.tiktok.com','vm.tiktok.com','vt.tiktok.com'].includes(host)){
  platform='TikTok';m=path.match(/^\/@([A-Za-z0-9_.]+)\/(video|photo)\/([0-9]+)$/);
  if(m){kind=m[2]==='video'?'Reels':'Carrosséis';key=m[3];url='https://www.tiktok.com'+path;}
  else if(['vm.tiktok.com','vt.tiktok.com'].includes(host)&&/^\/[A-Za-z0-9]+$/.test(path)){short=true;key=path.slice(1);kind='Auto';url='https://'+host+path+'/';}
  else if(/^\/t\/[A-Za-z0-9]+$/.test(path)){short=true;key=path.split('/').pop();kind='Auto';url='https://www.tiktok.com'+path+'/';}
 }else if(['pinterest.com','www.pinterest.com','br.pinterest.com','pt.pinterest.com','pinterest.com.br','www.pinterest.com.br','pin.it'].includes(host)){
  platform='Pinterest';kind='Auto';m=path.match(/^\/pin\/([0-9]+)$/);if(m){key=m[1];url='https://www.pinterest.com/pin/'+key+'/';}else if(host==='pin.it'&&/^\/[A-Za-z0-9]+$/.test(path)){short=true;key=path.slice(1);url='https://pin.it/'+key+'/';}
 }else if(['facebook.com','www.facebook.com','m.facebook.com','fb.com','fb.watch'].includes(host)&&path){platform='Facebook';kind='Auto';key=query.get('v')||path.slice(1).replaceAll('/','-').slice(0,120);url='https://'+host+path+u.search;}
 if(!url)throw Error('Use o link de um vídeo, Story, Pin ou publicação individual das plataformas disponíveis.');
 if(!formats.includes(format)||!goals.includes(goal))throw Error('Formato ou objetivo inválido.');
 return {url,platform,code:({Instagram:'IG',TikTok:'TT',Pinterest:'PIN',YouTube:'YT',Facebook:'FB'})[platform]+(short?'-SHORT':'')+(platform==='Instagram'&&kind==='Stories'?'-STORY':'')+'-'+key,format:format==='Auto'?kind:format,goal,short,supported:platform!=='Facebook'};
}
function command(rows){
 return 'COMANDO DE ANÁLISE MAGNÉTICA N1\nUse apenas os links abaixo e ferramentas de leitura autorizadas. Identifique a plataforma, resolva o conteúdo individual e preserve os códigos. Não publique nem entre em contas automaticamente. Se houver login, expiração ou bloqueio, informe o impedimento e solicite o arquivo autorizado.\n\n'+rows.map(row=>{let item;try{item=identify(row.url,row.format||'Auto',row.goal||goals[0]);}catch{return 'LINK PARA CONSULTA MANUAL: '+row.url;}return '['+item.code+'] '+item.platform+' | '+item.format+' | objetivo: '+item.goal+'\n'+item.url;}).join('\n\n')+'\n\nPara CADA referência: registre o que foi efetivamente acessado e a data; descreva ideia central, gancho dos primeiros 3 segundos, promessa, público, cortes/ritmo, legendas, grafismos, cores, estrutura, prova e CTA. Em Stories, avalie a sequência, conexão entre telas e convite à resposta. Em carrosséis, avalie capa, progressão slide a slide, legibilidade, curiosidade e CTA de salvar/compartilhar. Separe fatos observados de hipóteses. Use métricas apenas quando disponíveis com fonte e denominador; não declare viralidade só pelo estilo. Não invente visualizações, retenção ou conversões. Compare os objetivos alcance, engajamento, autoridade e vendas e proponha uma adaptação original em português, sem copiar falas, pessoas ou marcas. Entregue uma tabela por código, limites de acesso, evidências e plano de edição ou sequência de slides. Não presuma que todo post /p/ seja carrossel; confirme o número de mídias.';
}
function searchLinks(niche,format='Reels',goal=goals[0],audience=''){
 if(typeof niche!=='string'||niche.trim().length<3||niche.length>160)throw Error('Informe o nicho ou tema de 3 a 160 caracteres.');
 const query=[niche.trim(),audience.trim(),format==='Auto'?'':format,goal==='Alcance / viral'?'viral':goal].filter(Boolean).join(' ').slice(0,200),encoded=encodeURIComponent(query);
 return {query,links:[{platform:'Instagram',url:'https://www.instagram.com/explore/search/keyword/?q='+encoded},{platform:'TikTok',url:'https://www.tiktok.com/search?q='+encoded},{platform:'Pinterest',url:'https://www.pinterest.com/search/pins/?q='+encoded},{platform:'YouTube',url:'https://www.youtube.com/results?search_query='+encoded}]};
}
function discoveryCommand(niche,format,goal,audience){const search=searchLinks(niche,format,goal,audience);return 'BUSCA DE REFERÊNCIAS N1\nNicho: '+niche+'\nPúblico: '+(audience||'a confirmar')+'\nFormato: '+format+'\nObjetivo: '+goal+'\n\n'+search.links.map(row=>row.platform+': '+row.url).join('\n')+'\n\nPesquise referências públicas recentes e relevantes nestas plataformas. Selecione links individuais verificáveis, com autor, data da consulta e métricas quando visíveis. Não invente URLs nem afirme viralidade sem contexto. Informe bloqueios de login e expiração de Stories. Entregue até 3 candidatos por plataforma, sem duplicatas, separados por formato e objetivo. Para cada candidato, descreva gancho, estrutura e CTA observáveis e por que pode servir de referência. Depois aplique este protocolo:\n\n'+command([]);}
return {identify,command,searchLinks,discoveryCommand,goals,formats};
});
