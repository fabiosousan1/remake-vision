const {test}=require('node:test'),assert=require('node:assert/strict');
const {identify,command,searchLinks}=require('../plataformas-n1.js');
test('canonicaliza publicações e elimina rastreamento sem perder identificador',()=>{
 assert.equal(identify('https://youtu.be/BaW_jenozKc?si=tracking').url,'https://www.youtube.com/watch?v=BaW_jenozKc');
 assert.equal(identify('https://www.youtube.com/shorts/BaW_jenozKc').code,identify('https://www.youtube.com/watch?v=BaW_jenozKc&list=playlist').code);
 assert.equal(identify('https://instagram.com/reel/ABC123/?igsh=tracking').code,'IG-ABC123');
 assert.equal(identify('https://www.instagram.com/stories/user/12345/').format,'Stories');
 assert.equal(identify('https://www.tiktok.com/@user/photo/12345').format,'Carrosséis');
 assert.equal(identify('https://br.pinterest.com/pin/123456/?utm_source=x').url,'https://www.pinterest.com/pin/123456/');
});
test('rejeita domínios falsos, contas e endereços internos',()=>{
 for(const url of ['https://instagram.com.evil.com/reel/ABC','https://127.0.0.1/reel/ABC','https://www.youtube.com/playlist?list=x','https://www.instagram.com/user/','https://me@www.youtube.com/watch?v=BaW_jenozKc','javascript:alert(1)'])assert.throws(()=>identify(url),url);
});
test('diferencia links curtos e Stories sem confundir seus códigos',()=>{
 assert.notEqual(identify('https://pin.it/12345').code,identify('https://pinterest.com/pin/12345/').code);
 assert.notEqual(identify('https://instagram.com/stories/user/12345/').code,identify('https://instagram.com/p/12345/').code);
});
test('preserva vídeos diferentes na consulta manual existente do Facebook',()=>{
 const first=identify('https://facebook.com/watch/?v=123'),second=identify('https://facebook.com/watch/?v=456');
 assert.equal(first.supported,false);assert.notEqual(first.code,second.code);assert.notEqual(first.url,second.url);
});
test('gera busca codificada e protocolo de análise por formato',()=>{
 const result=searchLinks('edição & IA','Carrosséis','Vendas','criadores');assert.equal(result.links.length,4);
 for(const row of result.links)assert.ok(row.url.includes('%26'));
 const prompt=command([{url:'https://instagram.com/p/ABC/',format:'Carrosséis',goal:'Vendas'}]);
 assert.match(prompt,/IG-ABC/);assert.match(prompt,/slide a slide/);assert.match(prompt,/Não invente/);
});
