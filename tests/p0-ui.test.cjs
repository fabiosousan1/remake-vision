const {test}=require('node:test');const assert=require('node:assert/strict');const vm=require('node:vm');const fs=require('node:fs');const path=require('node:path');
function app(state={}){
 const nodes=new Map(), timers=new Map(), requests=[], listeners={}, session=new Map(), local=new Map();
 function element(){return {value:'',files:[],hidden:true,disabled:false,children:[],textContent:'',dataset:{},style:{},checked:false,
   after(n){nodes.set(n.id,n);},append(...a){this.children.push(...a)},replaceChildren(...a){this.children=a},add(){},pause(){},load(){},removeAttribute(k){delete this[k]},setAttribute(k,v){this[k]=v},addEventListener(k,fn){this['on'+k]=fn},remove(){},click(){},focus(){},dispatchEvent(){}};}
 const $=id=>{if(!nodes.has(id))nodes.set(id,element());return nodes.get(id)};$('edit-engine').value='custom';$('edit-caption-style').value='destaque';$('edit-motion-style').value='referencia';
 const context={$ ,BRIDGE_URL:'http://test',Option:function(t,v){this.textContent=t;this.value=v},console,Event:class{},
   sessionStorage:{getItem:k=>session.get(k)||null,removeItem:k=>session.delete(k),setItem:(k,v)=>session.set(k,v)},localStorage:{getItem:k=>local.get(k)||null,setItem:(k,v)=>local.set(k,v),removeItem:k=>local.delete(k)},confirm:()=>true,
   document:{hidden:false,querySelector(){return null},createElement:element,addEventListener(){},body:{appendChild(){}}},window:{addEventListener:(name,fn)=>{listeners[name]=fn}},
   URL:{createObjectURL(){return 'blob:test'},revokeObjectURL(){}},setTimeout(fn,delay){timers.set(delay,fn);return delay},clearTimeout(id){timers.delete(id)},
   bridgeRequest:async route=>route==='/edit-status'?state:{custom:true,reference:true,api_version:2},
   fetch:async(url)=>{requests.push(url);return {ok:true,blob:async()=>({size:10,type:'video/mp4'})}}};
 vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../editor-n1.js'),'utf8'),context);
 const settle=async()=>{for(let i=0;i<30;i++)await Promise.resolve()};
 return {$,state,requests,settle,listeners,poll:async()=>{await timers.get(5000)();await settle()}};
}
test('tela vazia bloqueia executar e exportar',async()=>{const a=app();await a.settle();assert.equal(a.$('edit-start').disabled,true);assert.equal(a.$('edit-result').disabled,true)});
test('resultado anterior exige recuperação explícita e não é baixado ao abrir',async()=>{const a=app({job_id:'old',finished:true,output:'result:opaque'});await a.settle();assert.equal(a.requests.length,0);assert.equal(a.$('edit-recover').hidden,false);assert.equal(a.$('edit-result').disabled,true);a.$('edit-recover').onclick();await a.settle();assert.equal(a.requests.length,1);assert.equal(a.$('edit-result').disabled,false)});
test('novo arquivo bloqueia o resultado velho e habilita executar',async()=>{const a=app({job_id:'old',finished:true,output:'result:opaque'});await a.settle();a.$('edit-recover').onclick();await a.settle();a.$('edit-video').files=[{name:'bruto.mp4',size:100}];a.$('edit-video').onchange();await a.poll();assert.equal(a.$('edit-result').disabled,true);assert.equal(a.$('edit-recover').hidden,true);assert.equal(a.$('edit-start').disabled,false);assert.equal(a.requests.length,1)});
test('erros técnicos não expõem caminhos',async()=>{const a=app({job_id:'bad',error:'Command [C:\\Users\\cliente\\python.exe] returned non-zero exit status 1'});await a.settle();a.$('edit-recover').onclick();await a.settle();assert.doesNotMatch(a.$('edit-status').textContent,/Users|python.exe|Command/);assert.match(a.$('edit-status').textContent,/Não foi possível/)});

test('preset VISION não é trocado ao selecionar, limpar referência ou carregar estilo',async()=>{
 const a=app();await a.settle();
 a.$('edit-engine').value='vision';
 a.$('edit-reference').files=[{name:'referencia.mp4',size:100}];
 a.listeners['n1-reference-change']();await a.settle();
 assert.equal(a.$('edit-engine').value,'vision');
 a.$('edit-reference').files=[];
 a.listeners['n1-reference-change']();await a.settle();
 assert.equal(a.$('edit-engine').value,'vision');
 a.$('edit-instructions').value='premium, zoom';a.$('edit-style-name').value='Teste';
 a.$('edit-style-save').onclick();
 a.$('edit-style-list').value='0';a.$('edit-style-list').onchange({target:a.$('edit-style-list')});
 assert.equal(a.$('edit-engine').value,'vision');
});

test('descartar recuperação oculta sem baixar nem apagar arquivo',async()=>{
 const a=app({job_id:'old',finished:true,output:'result:opaque'});await a.settle();
 assert.equal(a.$('edit-recover-discard').hidden,false);
 a.$('edit-recover-discard').onclick();await a.settle();
 assert.equal(a.$('edit-recover').hidden,true);
 assert.equal(a.$('edit-recover-discard').hidden,true);
 assert.equal(a.requests.length,0);
 await a.poll();
 assert.equal(a.$('edit-recover').hidden,true);
 assert.equal(a.requests.length,0);
});

test('P0 estático: sem dados pré-preenchidos, sem força para reference e com privacidade',()=>{
 const index=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');
 const editor=fs.readFileSync(path.join(__dirname,'../editor-n1.js'),'utf8');
 const refs=fs.readFileSync(path.join(__dirname,'../referencias-n1.js'),'utf8');
 assert.doesNotMatch(index,/id="google-doc-url"[^>]*value="https:\/\/docs\.google\.com\//);
 assert.doesNotMatch(index,/href="https:\/\/drive\.google\.com\/drive\/folders\/[A-Za-z0-9_-]{10,}"/);
 assert.doesNotMatch(index,/DRIVE_FOLDER_ID/);
 assert.doesNotMatch(index,/Selecione apenas um vídeo de referência e um vídeo bruto/);
 assert.match(index,/X-Vision-Pairing/);
 assert.match(index,/Versão de avaliação local para Windows/);
 assert.match(index,/privacy\.html/);assert.match(index,/terms\.html/);
 assert.match(index,/id="google-import"[^>]*disabled/);
 assert.match(index,/id="google-disconnect"[^>]*disabled/);
 assert.match(index,/id="drive-sync"[^>]*disabled/);
 assert.match(index,/id="bridge-download"[^>]*disabled/);
 assert.match(editor,/engine\.value==='vision'/);
 assert.match(refs,/clear-saved-references/);
 assert.match(refs,/unavailableCount/);
 assert.doesNotMatch(refs,/title\.title=row\.file/);
 for(const file of ['privacy.html','terms.html']){
   const page=fs.readFileSync(path.join(__dirname,'..',file),'utf8');
   assert.match(page,/avaliação local/i);
   assert.doesNotMatch(page,/R\$\s*\d/);
 }
});
