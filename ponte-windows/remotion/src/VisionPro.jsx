import React from 'react';
import {AbsoluteFill,Sequence,OffthreadVideo,Img,staticFile,useCurrentFrame,useVideoConfig,interpolate,Easing,spring} from 'remotion';
import {loadFont} from '@remotion/fonts';
loadFont({family:'VisionAnton',url:staticFile('fonts/Anton.ttf'),weight:'400'});
loadFont({family:'VisionMontserrat',url:staticFile('fonts/Montserrat.ttf'),weight:'100 900'});
const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp',easing:Easing.bezier(.2,.8,.2,1)};
const linear={extrapolateLeft:'clamp',extrapolateRight:'clamp'};
const AUTHORITY_PANEL_TOP=72;
function authorityPanelHeight(scene,brand={}){
 if(!scene)return 0;
 if(scene.kind==='authority-opening')return (scene.title.length>28?875:820)+(brand.name||brand.signature?0:-72);
 if(scene.variant==='storyboard')return 855;
 if(scene.variant==='search')return 785;
 if(scene.variant==='tool')return 840;
 if(scene.variant==='before-after')return 805;
 if(scene.variant==='brand')return 745;
 if(scene.variant==='comment')return 800;
 if(scene.kind==='number')return 780;
 if(scene.kind==='card'){
  const lines=Math.max(1,Math.ceil(scene.title.length/19));
  const items=(scene.checklistItems||[]).length;
  return 710+(lines-1)*64+items*54;
 }
 const lines=Math.max(1,Math.ceil(scene.title.length/11));
 return 710+(lines-1)*118;
}
function authoritySplitTop(scene,brand={}){
 if(!scene)return 0;
 const panelTop=scene.kind==='authority-opening'?54:AUTHORITY_PANEL_TOP;
 return panelTop+authorityPanelHeight(scene,brand)+22;
}

function Footage({source,scenes,hookScene,grade,cinematic=false,brand={}}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const all=hookScene?[hookScene,...scenes]:scenes;
 const scene=all.find(s=>f>=Math.round(s.start*fps)&&f<Math.round(s.end*fps));
 const local=scene?f-Math.round(scene.start*fps):0;
 const end=scene?Math.max(1,Math.round((scene.end-scene.start)*fps)):20;
 const entry=scene?.entryFrames||8,exit=scene?.exitFrames||8;
 const zoom=scene?interpolate(local,[0,entry,Math.max(entry+1,end-exit),end],[1,scene.zoom,scene.zoom,1],clamp):1;
 const authoritySplit=cinematic&&scene&&(scene.kind==='authority-opening'||scene.effect?.startsWith('authority-'));
 const split=authoritySplit?interpolate(local,[0,entry,Math.max(entry+1,end-exit),end],[0,1,1,0],clamp):0;
 const top=Math.round(authoritySplitTop(scene,brand)*split);
 const inset=Math.round(72*split),bottomInset=Math.round(54*split);
 const objectY=interpolate(split,[0,1],[38,8],linear);
 const originY=interpolate(split,[0,1],[38,18],linear);
 const lightScene=scene&&['card','storyboard','comment','search','before-after'].includes(scene.variant||scene.kind);
 const cameraProgress=scene?interpolate(local,[0,end],[0,1],linear):0;
 const panX=scene?.camera==='pan-left'?interpolate(cameraProgress,[0,1],[34,-34],linear):scene?.camera==='pan-right'?interpolate(cameraProgress,[0,1],[-34,34],linear):0;
 const cameraZoom=scene?.camera==='push-in'?interpolate(cameraProgress,[0,1],[1,1.07],linear):1;
 return <>
  {cinematic&&<AbsoluteFill style={{background:lightScene?'#F4F1E8':'#0B100E',backgroundImage:lightScene?'radial-gradient(circle at 85% 8%,#D7FF6233,transparent 34%),repeating-linear-gradient(90deg,transparent 0 89px,#1417130D 90px)':'radial-gradient(circle at 85% 8%,#D7FF6222,transparent 34%),repeating-linear-gradient(90deg,transparent 0 89px,#FFFFFF0D 90px)',opacity:split}}/>}
  <AbsoluteFill style={{top,left:inset,right:inset,height:1920-top-bottomInset,overflow:'hidden',background:'radial-gradient(circle at 50% 22%,#FF962E2E,transparent 46%),linear-gradient(180deg,#101713,#070B08)',border:split>.02?`3px solid ${brand.accent||'#fff'}`:'none',borderRadius:Math.round(38*split),boxShadow:split>.02?'0 34px 90px #0007':'none',display:'flex',justifyContent:'center',alignItems:'flex-start'}}>
   <OffthreadVideo src={staticFile(source)} style={{width:`${Math.round(interpolate(split,[0,1],[100,58],linear))}%`,height:'100%',objectFit:'cover',objectPosition:`50% ${objectY}%`,scale:zoom*cameraZoom,translate:`${Math.round(panX*split)}px 0px`,transformOrigin:`50% ${originY}%`,filter:grade,borderRadius:Math.round(30*split),boxShadow:split>.02?'0 26px 70px #0009':'none'}}/>
  </AbsoluteFill>
 </>;
}

function CheckMark({accent,progress}){
 const dash=interpolate(progress,[0,1],[90,0],linear);
 return <svg width="76" height="76" viewBox="0 0 76 76" style={{flex:'0 0 auto'}}>
  <circle cx="38" cy="38" r="32" fill="none" stroke={accent} strokeWidth="5" opacity=".9"/>
  <path d="M22 39 L34 51 L56 26" fill="none" stroke={accent} strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="90" strokeDashoffset={dash}/>
 </svg>;
}


const ICON_PATHS={
 ai:'M12 3l1.7 4.6L18 9l-4.3 1.4L12 15l-1.7-4.6L6 9l4.3-1.4L12 3zM19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15zM5 16l.7 1.8L7.5 18.5l-1.8.7L5 21l-.7-1.8L2.5 18.5l1.8-.7L5 16z',
 tool:'M14.7 6.3a4.5 4.5 0 0 0-6 6L3 18l3 3 5.7-5.7a4.5 4.5 0 0 0 6-6L14 13l-3-3 3.7-3.7z',
 content:'M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zm3 4v2h8V7H8zm0 4v2h8v-2H8zm0 4v2h5v-2H8z',
 social:'M7 2h10a5 5 0 0 1 5 5v10a5 5 0 0 1-5 5H7a5 5 0 0 1-5-5V7a5 5 0 0 1 5-5zm5 6a4 4 0 1 0 0 8 4 4 0 0 0 0-8zm5.5-1.2a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z',
 comment:'M4 4h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H9l-5 4v-4H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zm3 4v2h10V8H7zm0 4v2h6v-2H7z',
 share:'M13 5.5V3l8 7-8 7v-2.5c-5 0-8.5 1.6-11 5 .5-6.5 4-11.5 11-14z',
 follow:'M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm-7 9c.8-3.4 3.5-5 7-5s6.2 1.6 7 5H3zm15-9h3v3h3v3h-3v3h-3v-3h-3v-3h3v-3z',
 audience:'M8 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zm8 0a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2 20c.7-3 3-4.5 6-4.5s5.3 1.5 6 4.5H2zm12.5-.5c.8-2.2 2.4-3.5 4.7-3.9 1.7.5 2.8 1.8 3.3 3.9h-8z',
 problem:'M12 3L22 20H2L12 3zm-1 6v5h2V9h-2zm0 7v2h2v-2h-2z',
 tip:'M12 2a7 7 0 0 1 4 12.7c-.6.5-1 1.2-1 2.3h-6c0-1.1-.4-1.8-1-2.3A7 7 0 0 1 12 2zM9 19h6v2H9v-2zm1 3h4v1h-4v-1z',
 script:'M6 2h9l5 5v15H6V2zm8 1.5V8h4.5L14 3.5zM9 12v2h7v-2H9zm0 4v2h7v-2H9z',
 clock:'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 5h-2v6l5 3 1-1.7-4-2.3V7z',
 play:'M6 3l16 9-16 9V3z',
 heart:'M12 21s-8-4.9-10.5-9.4C-.2 8 2 4 6 4c2.4 0 4.7 1.4 6 3.4C13.3 5.4 15.6 4 18 4c4 0 6.2 4 4.5 7.6C20 16.1 12 21 12 21z',
 search:'M10 2a8 8 0 1 0 4.9 14.3l5 5 1.8-1.8-5-5A8 8 0 0 0 10 2zm0 3a5 5 0 1 1 0 10 5 5 0 0 1 0-10z',
 check:'M9 16.2L4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4L9 16.2z',
 question:'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm.2 15.5a1.8 1.8 0 1 1 0 3.6 1.8 1.8 0 0 1 0-3.6zM12 6c2.5 0 4.5 1.6 4.5 3.8 0 3-3.5 3.4-3.5 5.7h-2c0-3.4 3.5-3.8 3.5-5.7 0-1-.9-1.8-2.5-1.8-1.4 0-2.4.8-2.7 2L7.4 9C8 7.2 9.8 6 12 6z',
 eye:'M12 5c5 0 9.3 3 11 7-1.7 4-6 7-11 7S2.7 16 1 12c1.7-4 6-7 11-7zm0 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8z',
 grid:'M3 3h8v8H3V3zm10 0h8v8h-8V3zM3 13h8v8H3v-8zm10 0h8v8h-8v-8z',
 phone:'M7 2h10a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm5 18a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z',
 compare:'M4 5h7v14H4V5zm9 0h7v14h-7V5zM6 8v2h3V8H6zm9 0v2h3V8h-3zm-9 4v2h3v-2H6zm9 0v2h3v-2h-3z',
 practice:'M4 3h16v18H4V3zm3 3v12l10-6L7 6z'
};
function WordIcon({name,size=54,color='currentColor'}){
 return <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" style={{flex:'0 0 auto'}}><path d={ICON_PATHS[name]||ICON_PATHS.ai} fill={color}/></svg>;
}
function sceneVisuals(scene){
 const text=`${scene.title||''} ${(scene.checklistItems||[]).join(' ')}`.toLowerCase();
 if(scene.kind==='authority-opening')return [['ai','IA'],['social','redes sociais'],['content','conteúdo']];
 if(scene.variant==='tool')return [['ai','ferramenta de IA'],['content','conteúdo'],['social','post']];
 if(scene.variant==='storyboard'&&text.includes('ninguém'))return [['comment','comentário'],['share','compartilhar'],['follow','seguir']];
 if(scene.variant==='search')return [['social','rede social'],['grid','5 posts'],['phone','celular']];
 if(scene.variant==='before-after')return [['search','pedido'],['audience','público'],['social','conteúdo']];
 if(scene.variant==='comment')return [['follow','seguir'],['comment','comentário'],['practice','na prática']];
 if(text.trim()==='problema')return [['problem','problema'],['ai','IA'],['tip','solução']];
 if(text.includes('quem você'))return [['audience','público'],['follow','perfil'],['content','conteúdo']];
 if(text.includes('diferença'))return [['compare','antes / depois'],['search','pedido'],['social','post']];
 if(text.includes('dificuldades')||text.includes('público'))return [['audience','público'],['question','dúvida'],['comment','perguntar']];
 if(scene.kind==='number'||text.includes('30'))return [['script','roteiro'],['clock','30s'],['play','abertura']];
 if(text.includes('curiosidade'))return [['ai','gancho'],['eye','atenção'],['play','assistir']];
 if(text.includes('aplicar')||text.includes('dica'))return [['tip','dica'],['check','aplicar hoje'],['problem','resolver']];
 if(text.includes('percebeu'))return [['eye','percebeu'],['ai','ideia'],['check','entendeu']];
 if(text.includes('criar'))return [['content','criar'],['play','assistir'],['audience','pessoas']];
 if(text.includes('assistir'))return [['play','assistir'],['heart','interesse'],['follow','seguir']];
 return [['ai','ideia'],['content','conteúdo'],['social','rede social']];
}
function VisualStrip({scene,brand,light=false,delay=24}){
 const f=useCurrentFrame();
 const visuals=sceneVisuals(scene);
 return <div style={{display:'grid',gridTemplateColumns:`repeat(${visuals.length},1fr)`,gap:14,marginTop:24}}>
  {visuals.map(([icon,label],i)=>{
   const p=interpolate(f,[delay+i*9,delay+14+i*9],[0,1],clamp);
   return <div key={icon+label} style={{opacity:p,translate:`0px ${Math.round((1-p)*26)}px`,scale:.92+p*.08,minHeight:104,borderRadius:22,padding:'16px 14px',display:'flex',alignItems:'center',gap:14,background:light?'#FFFFFF':'#FFFFFF14',border:`2px solid ${light?'#14171322':brand.accent+'66'}`,color:light?'#141713':'#fff',boxShadow:'0 16px 36px #0002'}}>
    <span style={{width:64,height:64,borderRadius:20,background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center'}}><WordIcon name={icon} size={42}/></span>
    <span style={{fontFamily:'VisionMontserrat',fontWeight:900,fontSize:27,lineHeight:1.12}}>{label}</span>
   </div>;
  })}
 </div>;
}

function visualKind(scene){
 const text=`${scene.title||''} ${(scene.checklistItems||[]).join(' ')}`.toLowerCase();
 if(scene.kind==='authority-opening')return 'ia-phone';
 if(scene.variant==='tool')return 'chat';
 if(scene.variant==='storyboard'&&text.includes('ninguém'))return 'social-actions';
 if(scene.variant==='search')return 'five-posts';
 if(scene.variant==='before-after')return 'before-after';
 if(scene.variant==='comment'||scene.variant==='brand')return 'profile';
 if(text.trim()==='problema')return 'problem';
 if(text.includes('quem você'))return 'profile-audience';
 if(text.includes('diferença'))return 'compare';
 if(text.includes('dificuldades')||text.includes('público'))return 'audience';
 if(scene.kind==='number'||text.includes('30'))return 'script-clock';
 if(text.includes('curiosidade'))return 'eye-hook';
 if(text.includes('aplicar')||text.includes('dica'))return 'checklist-big';
 if(text.includes('percebeu'))return 'idea';
 if(text.includes('criar'))return 'create-watch';
 if(text.includes('assistir'))return 'watch';
 return 'ia-phone';
}
function PhoneMock({brand,icon='social',label='',style={},dark=false,accentImage=false}){
 return <div style={{position:'absolute',width:288,height:392,borderRadius:42,background:dark?'#0B100E':'#FFFFFF',border:`5px solid ${dark?brand.accent:'#141713'}`,boxShadow:'0 30px 64px #0006',padding:'22px 18px',boxSizing:'border-box',color:dark?'#fff':'#141713',...style}}>
  <div style={{width:74,height:10,borderRadius:8,background:dark?'#FFFFFF55':'#14171333',margin:'0 auto 16px'}}/>
  <div style={{height:212,borderRadius:26,background:accentImage?brand.accent:`linear-gradient(145deg,${brand.accent},#FFE3C2 58%,#F7F3EA)`,display:'flex',alignItems:'center',justifyContent:'center',color:'#10130F',overflow:'hidden',position:'relative'}}>
   <div style={{position:'absolute',inset:0,backgroundImage:'repeating-linear-gradient(90deg,transparent 0 35px,#10130F14 36px),repeating-linear-gradient(0deg,transparent 0 35px,#10130F12 36px)'}}/>
   <WordIcon name={icon} size={132}/>
  </div>
  <div style={{display:'flex',gap:14,marginTop:16,color:dark?'#fff':'#141713'}}><WordIcon name="heart" size={34}/><WordIcon name="comment" size={34}/><WordIcon name="share" size={34}/><span style={{marginLeft:'auto'}}><WordIcon name="follow" size={34}/></span></div>
  {label&&<div style={{fontFamily:'VisionMontserrat',fontWeight:900,fontSize:25,lineHeight:1.15,marginTop:10}}>{label}</div>}
 </div>;
}
function BigBubble({brand,icon,label,style={},dark=false}){
 const f=useCurrentFrame();const p=interpolate(f,[16,34],[0,1],clamp);const floatY=Math.sin(f/15+(label.length%5))*5;
 return <div style={{position:'absolute',display:'flex',alignItems:'center',gap:14,background:dark?'#0B100E':'#FFFFFF',color:dark?'#fff':'#141713',border:`3px solid ${brand.accent}`,borderRadius:999,padding:'14px 22px 14px 14px',boxShadow:'0 22px 48px #0005',opacity:p,translate:`0px ${Math.round((1-p)*24+floatY)}px`,fontFamily:'VisionMontserrat',fontWeight:900,fontSize:27,whiteSpace:'nowrap',maxWidth:470,...style}}>
  <span style={{width:66,height:66,borderRadius:'50%',background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center'}}><WordIcon name={icon} size={44}/></span>{label}
 </div>;
}

function Book3D({brand,title='conteúdo',subtitle='guia prático',style={},flat=false}){
 const f=useCurrentFrame();const p=interpolate(f,[10,34],[0,1],clamp);
 const floatY=Math.sin(f/16)*6;
 return <div style={{position:'absolute',width:302,height:368,perspective:900,opacity:p,translate:`0px ${Math.round((1-p)*36+floatY)}px`,...style}}>
  <div style={{position:'absolute',inset:0,transformStyle:'preserve-3d',rotate:flat?'0deg':`y ${-24+p*8}deg`,transformOrigin:'left center'}}>
   <div style={{position:'absolute',left:26,top:8,right:-8,bottom:8,background:'#F7F3EA',borderRadius:'6px 18px 18px 6px',boxShadow:'0 30px 60px #0006',backgroundImage:'repeating-linear-gradient(0deg,transparent 0 17px,#14171322 18px)'}}/>
   <div style={{position:'absolute',left:0,top:0,right:18,bottom:0,background:`linear-gradient(150deg,${brand.accent},#C85F12)`,borderRadius:'8px 22px 22px 8px',border:'4px solid #10130F',padding:'30px 26px',boxSizing:'border-box',color:'#10130F',boxShadow:'inset 14px 0 0 #10130F33'}}>
    <div style={{fontFamily:'VisionMontserrat',fontWeight:900,fontSize:20,letterSpacing:3}}>LIVRO GUIA</div>
    <div style={{fontFamily:'VisionAnton',fontSize:58,lineHeight:1,textTransform:'uppercase',marginTop:18}}>{title}</div>
    <div style={{fontFamily:"Georgia,'Times New Roman',serif",fontStyle:'italic',fontSize:30,marginTop:16}}>{subtitle}</div>
    <div style={{position:'absolute',left:26,bottom:26,width:72,height:72,borderRadius:'50%',background:'#10130F',color:brand.accent,display:'flex',alignItems:'center',justifyContent:'center'}}><WordIcon name="content" size={44}/></div>
   </div>
   {!flat&&<div style={{position:'absolute',left:-16,top:6,bottom:6,width:30,background:'#8A3E08',border:'4px solid #10130F',borderRadius:8,transform:'rotateY(-58deg)',transformOrigin:'right center'}}/>}
  </div>
 </div>;
}
function MiniVideoPhone({brand,source,label='vídeo de exemplo',style={},dark=false}){
 const f=useCurrentFrame();const floatY=Math.sin(f/18)*5;
 return <div style={{position:'absolute',width:302,height:400,borderRadius:44,background:dark?'#0B100E':'#FFFFFF',border:`5px solid ${dark?brand.accent:'#141713'}`,boxShadow:'0 32px 68px #0006',padding:'18px 16px',boxSizing:'border-box',translate:`0px ${Math.round(floatY)}px`,...style}}>
  <div style={{width:74,height:10,borderRadius:8,background:dark?'#FFFFFF55':'#14171333',margin:'0 auto 12px'}}/>
  <div style={{position:'relative',height:252,borderRadius:26,overflow:'hidden',background:'#0B100E'}}>
   {source?<OffthreadVideo src={staticFile(source)} volume={0} startFrom={240} style={{width:'100%',height:'100%',objectFit:'cover',objectPosition:'50% 18%'}}/>:<div style={{height:'100%',background:`linear-gradient(145deg,${brand.accent},#F7F3EA)`,display:'flex',alignItems:'center',justifyContent:'center'}}><WordIcon name="play" size={90}/></div>}
   <span style={{position:'absolute',left:14,bottom:14,width:52,height:52,borderRadius:'50%',background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center',boxShadow:'0 14px 30px #0006'}}><WordIcon name="play" size={30}/></span>
   <span style={{position:'absolute',right:12,top:12,background:'#0B100ED9',color:'#fff',borderRadius:999,padding:'6px 12px',fontFamily:'VisionMontserrat',fontWeight:900,fontSize:19}}>exemplo</span>
  </div>
  <div style={{display:'flex',gap:14,marginTop:14,color:dark?'#fff':'#141713'}}><WordIcon name="heart" size={34}/><WordIcon name="comment" size={34}/><WordIcon name="share" size={34}/><span style={{marginLeft:'auto'}}><WordIcon name="follow" size={34}/></span></div>
  <div style={{fontFamily:'VisionMontserrat',fontWeight:900,fontSize:25,lineHeight:1.15,marginTop:8,color:dark?'#fff':'#141713'}}>{label}</div>
 </div>;
}
function FilmPoster({brand,source,title='curiosidade'}){
 return <div style={{position:'absolute',left:44,right:44,top:24,bottom:24,borderRadius:26,background:'#0B100E',border:`4px solid ${brand.accent}`,overflow:'hidden',boxShadow:'0 30px 64px #0006',display:'flex'}}>
  <div style={{width:44,background:'#050807',display:'flex',flexDirection:'column',justifyContent:'space-around',alignItems:'center'}}>{[0,1,2,3,4].map(i=><span key={i} style={{width:22,height:30,borderRadius:6,background:'#F7F3EA'}}/>)}</div>
  <div style={{position:'relative',flex:1}}>
   {source&&<OffthreadVideo src={staticFile(source)} volume={0} startFrom={360} style={{position:'absolute',inset:0,width:'100%',height:'100%',objectFit:'cover',objectPosition:'50% 30%',opacity:.96}}/>}
   <div style={{position:'absolute',inset:0,background:'linear-gradient(90deg,#0B100EB8,transparent 55%),linear-gradient(0deg,#0B100ED9,transparent 55%)'}}/>
   <div style={{position:'absolute',left:34,top:26,fontFamily:'VisionMontserrat',fontWeight:900,fontSize:21,letterSpacing:4,color:brand.accent}}>CARTAZ EDITORIAL</div>
   <div style={{position:'absolute',left:34,bottom:28,right:30,fontFamily:'VisionAnton',fontSize:84,lineHeight:.95,textTransform:'uppercase',color:'#fff'}}>{title}<span style={{display:'block',fontFamily:"Georgia,'Times New Roman',serif",fontStyle:'italic',textTransform:'none',fontSize:38,color:brand.accent,marginTop:10}}>abertura que prende o olho</span></div>
  </div>
  <div style={{width:44,background:'#050807',display:'flex',flexDirection:'column',justifyContent:'space-around',alignItems:'center'}}>{[0,1,2,3,4].map(i=><span key={i} style={{width:22,height:30,borderRadius:6,background:'#F7F3EA'}}/>)}</div>
 </div>;
}

function BigVisual({scene,brand,light=false,height=425,source=null}){
 const f=useCurrentFrame();const kind=visualKind(scene);
 const enter=interpolate(f,[8,30],[0,1],clamp);
 const bg=light?`linear-gradient(145deg,#FFFFFF,#F1E9D8 55%,${brand.accent}55)`:`linear-gradient(145deg,#162019,#0B100E 58%,${brand.accent}33)`;
 const ink=light?'#141713':'#fff';
 const wrap={position:'relative',height,marginTop:24,borderRadius:28,overflow:'hidden',background:bg,border:`3px solid ${brand.accent}`,boxShadow:'inset 0 0 0 2px #FFFFFF22,0 24px 54px #0004',opacity:enter,translate:`0px ${Math.round((1-enter)*30)}px`,scale:.97+enter*.03,rotate:`${(1-enter)*-0.6}deg`,color:ink};
 const gridBg=<div style={{position:'absolute',inset:0,backgroundImage:`repeating-linear-gradient(90deg,transparent 0 71px,${brand.accent}26 72px),repeating-linear-gradient(0deg,transparent 0 71px,${brand.accent}1F 72px)`}}/>;
 const giant=(icon,label,sub)=><>
   <div style={{position:'absolute',left:44,top:56,width:286,height:286,borderRadius:'50%',background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center',boxShadow:`0 30px 70px ${brand.accent}66`}}><WordIcon name={icon} size={184}/></div>
   <div style={{position:'absolute',left:366,right:30,top:84,fontFamily:'VisionAnton',fontSize:92,lineHeight:.98,textTransform:'uppercase'}}>{label}</div>
   {sub&&<div style={{position:'absolute',left:370,right:36,top:262,fontFamily:'VisionMontserrat',fontWeight:800,fontSize:31,lineHeight:1.25,opacity:.86}}>{sub}</div>}
 </>;
 let body=null;
 if(kind==='ia-phone')body=<><PhoneMock brand={brand} icon="social" label="rede social" style={{left:54,top:8,rotate:'-4deg'}}/><BigBubble brand={brand} icon="ai" label="IA" style={{right:44,top:42}}/><BigBubble brand={brand} icon="comment" label="comentário" style={{right:44,top:142}} dark/><BigBubble brand={brand} icon="follow" label="seguir" style={{right:44,top:242}}/></>;
 else if(kind==='chat')body=<>
   <div style={{position:'absolute',left:42,right:42,top:30,bottom:30,borderRadius:30,background:light?'#fff':'#F7F3EA',color:'#141713',padding:'28px 32px',boxShadow:'0 28px 60px #0005'}}>
    <div style={{display:'flex',alignItems:'center',gap:18}}><span style={{width:76,height:76,borderRadius:24,background:brand.accent,display:'flex',alignItems:'center',justifyContent:'center'}}><WordIcon name="ai" size={52}/></span><span style={{fontFamily:'VisionAnton',fontSize:46,textTransform:'uppercase'}}>ferramenta de IA</span></div>
    <div style={{marginTop:26,marginLeft:70,background:'#141713',color:'#fff',borderRadius:'26px 26px 6px 26px',padding:'20px 26px',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:32}}>criar um conteúdo</div>
    <div style={{marginTop:18,marginRight:110,background:'#EFE7D8',borderRadius:'26px 26px 26px 6px',padding:'18px 24px',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:30}}>post pronto para revisar</div>
   </div></>;
 else if(kind==='social-actions')body=<><PhoneMock brand={brand} icon="content" label="post publicado" style={{left:40,top:8,rotate:'-3deg'}}/><BigBubble brand={brand} icon="comment" label="ninguém comentou" style={{right:36,top:34}}/><BigBubble brand={brand} icon="share" label="ninguém compartilhou" style={{right:36,top:132}} dark/><BigBubble brand={brand} icon="follow" label="ninguém seguiu" style={{right:36,top:230}}/></>;
 else if(kind==='five-posts')body=<>{[0,1,2,3,4].map(i=><div key={i} style={{position:'absolute',left:34+i*144,top:52+(i%2)*40,width:162,height:300,borderRadius:28,background:i===2?brand.accent:(light?'#141713':'#F7F3EA'),color:i===2?'#10130F':(light?'#fff':'#141713'),border:`4px solid ${i===2?'#10130F':brand.accent}`,padding:18,boxSizing:'border-box',rotate:`${(i-2)*3}deg`,boxShadow:'0 26px 54px #0005',opacity:interpolate(f,[12+i*7,26+i*7],[0,1],clamp)}}><WordIcon name={i%3===0?'social':i%3===1?'content':'play'} size={64}/><div style={{fontFamily:'VisionAnton',fontSize:40,marginTop:18}}>POST {i+1}</div><div style={{height:8,borderRadius:8,background:'currentColor',opacity:.55,marginTop:22}}/><div style={{height:8,width:'68%',borderRadius:8,background:'currentColor',opacity:.35,marginTop:10}}/></div>)}</>;
 else if(kind==='before-after'||kind==='compare')body=<><PhoneMock brand={brand} icon="search" label="pedido genérico" style={{left:70,top:34,rotate:'-5deg',scale:1.14}}/><div style={{position:'absolute',left:'50%',top:118,translate:'-50% 0px',width:92,height:92,borderRadius:'50%',background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center',fontFamily:'VisionAnton',fontSize:58,zIndex:3,boxShadow:'0 22px 48px #0006'}}>→</div><PhoneMock brand={brand} icon="audience" label="dúvida do público" dark accentImage style={{right:70,top:34,rotate:'5deg',scale:1.14}}/></>;
 else if(kind==='profile')body=<>
   <div style={{position:'absolute',left:52,top:24,width:340,height:360,borderRadius:32,background:light?'#141713':'#F7F3EA',color:light?'#fff':'#141713',padding:26,boxSizing:'border-box',boxShadow:'0 28px 60px #0005'}}>
    <div style={{display:'flex',alignItems:'center',gap:18}}><span style={{width:86,height:86,borderRadius:'50%',background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center',fontFamily:'VisionAnton',fontSize:46}}>{(brand.name||'V').trim().charAt(0).toUpperCase()}</span><span style={{fontFamily:'VisionMontserrat',fontWeight:900,fontSize:30,lineHeight:1.15}}>{brand.signature||brand.name}</span></div>
    <div style={{marginTop:24,background:brand.accent,color:'#10130F',borderRadius:999,padding:'15px 22px',textAlign:'center',fontFamily:'VisionMontserrat',fontWeight:900,fontSize:31}}>seguir</div>
    <div style={{display:'grid',gridTemplateColumns:'repeat(3,1fr)',gap:10,marginTop:20}}>{['social','content','play','comment','heart','share'].map((icon,i)=><div key={i} style={{height:64,borderRadius:14,background:i%2?brand.accent:'#FFFFFF2E',color:i%2?'#10130F':'currentColor',display:'flex',alignItems:'center',justifyContent:'center'}}><WordIcon name={icon} size={34}/></div>)}</div>
   </div><BigBubble brand={brand} icon="comment" label="me segue" style={{right:48,top:58}}/><BigBubble brand={brand} icon="practice" label="na prática" style={{right:48,top:162}} dark/><BigBubble brand={brand} icon="follow" label="novos seguidores" style={{right:48,top:266}}/></>;
 else if(kind==='audience'||kind==='profile-audience')body=<><MiniVideoPhone brand={brand} source={source} label="especialista falando" dark style={{left:40,top:26,scale:1.1,rotate:'-3deg',zIndex:2}}/>
   <BigBubble brand={brand} icon="audience" label="público certo" style={{right:44,bottom:118}} dark/><BigBubble brand={brand} icon="comment" label="vergonha de perguntar" style={{right:44,bottom:28}}/>
   <div style={{position:'absolute',right:44,top:30,width:300,height:210,borderRadius:'42px 42px 42px 8px',background:'#fff',color:'#141713',border:`4px solid ${brand.accent}`,display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',boxShadow:'0 28px 60px #0005'}}><span style={{fontFamily:'VisionAnton',fontSize:104,lineHeight:.9,color:brand.accent}}>?</span><span style={{fontFamily:'VisionMontserrat',fontWeight:900,fontSize:29}}>dúvida do público</span></div></>;
 else if(kind==='problem')body=<>{giant('problem','problema','não é a IA. É o pedido.')}<BigBubble brand={brand} icon="tip" label="solução" style={{right:44,bottom:34}} dark/></>;
 else if(kind==='script-clock')body=<>
   <Book3D brand={brand} title="roteiro" subtitle="30 segundos de abertura" style={{left:64,top:12}}/>
   <div style={{position:'absolute',right:76,top:34,width:262,height:262,borderRadius:'50%',background:brand.accent,color:'#10130F',display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',boxShadow:`0 30px 70px ${brand.accent}66`}}><WordIcon name="clock" size={92}/><span style={{fontFamily:'VisionAnton',fontSize:74,lineHeight:1}}>30s</span></div></>;
 else if(kind==='eye-hook')body=<FilmPoster brand={brand} source={source} title="curiosidade"/>;
 else if(kind==='checklist-big')body=<>
   <Book3D brand={brand} title="dica" subtitle="aplicar hoje" flat style={{left:26,top:34,scale:.9}}/><div style={{position:'absolute',left:306,right:36,top:26,bottom:26,borderRadius:30,background:light?'#141713':'#F7F3EA',color:light?'#fff':'#141713',padding:'26px 34px',boxSizing:'border-box',boxShadow:'0 28px 60px #0005'}}>
    {(scene.checklistItems?.length?scene.checklistItems:['uma dica','aplicar hoje','resolver um problema']).slice(0,3).map((item,i)=><div key={i} style={{display:'flex',alignItems:'center',gap:20,marginTop:i?20:4,opacity:interpolate(f,[14+i*12,28+i*12],[0,1],clamp)}}><span style={{width:64,height:64,borderRadius:'50%',background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center',fontSize:38,fontWeight:900}}>✓</span><span style={{fontFamily:'VisionMontserrat',fontWeight:900,fontSize:34}}>{item}</span></div>)}
   </div></>;
 else if(kind==='idea')body=<><Book3D brand={brand} title="percebeu?" subtitle="a ideia ficou clara" flat style={{left:64,top:12}}/><BigBubble brand={brand} icon="tip" label="ideia clara" style={{right:52,top:64}}/><BigBubble brand={brand} icon="check" label="entendeu" style={{right:52,top:172}} dark/></>;
 else if(kind==='watch')body=<><MiniVideoPhone brand={brand} source={source} label="assistir até o fim" dark style={{left:56,top:26,rotate:'-4deg',scale:1.12}}/><BigBubble brand={brand} icon="heart" label="interesse" style={{right:52,top:58}}/><BigBubble brand={brand} icon="eye" label="atenção" style={{right:52,top:162}} dark/><BigBubble brand={brand} icon="follow" label="seguir" style={{right:52,top:266}}/></>;
 else if(kind==='create-watch')body=<><Book3D brand={brand} title="conteúdo" subtitle="que as pessoas assistem" style={{left:36,top:14,scale:.92}}/><MiniVideoPhone brand={brand} source={source} label="vídeo de exemplo" style={{left:330,top:2,rotate:'3deg'}}/><BigBubble brand={brand} icon="play" label="pessoas assistem" style={{right:44,top:58}}/><BigBubble brand={brand} icon="audience" label="público certo" style={{right:44,top:162}} dark/><BigBubble brand={brand} icon="heart" label="chama atenção" style={{right:44,top:266}}/></>;
 else body=<>{giant('ai','imagem da palavra','cena grande na tela')}</>;
 return <div style={wrap}>{gridBg}{body}<div style={{position:'absolute',top:-40,bottom:-40,width:150,left:`${interpolate(f,[18,58],[-18,112],clamp)}%`,background:'linear-gradient(90deg,transparent,#FFFFFF38,transparent)',rotate:'14deg',pointerEvents:'none'}}/></div>;
}

function SocialPostGrid({brand}){
 const f=useCurrentFrame();
 return <div style={{display:'grid',gridTemplateColumns:'repeat(5,1fr)',gap:12,marginTop:24}}>
  {[0,1,2,3,4].map(i=><div key={i} style={{height:118,borderRadius:18,background:i===2?brand.accent:'#141713',color:i===2?'#10130F':'#fff',padding:12,opacity:interpolate(f,[18+i*6,30+i*6],[0,1],clamp),translate:`0px ${Math.round((1-interpolate(f,[18+i*6,30+i*6],[0,1],clamp))*22)}px`,boxShadow:'0 16px 34px #0003'}}>
   <WordIcon name={i%3===0?'social':i%3===1?'content':'play'} size={34}/>
   <div style={{height:7,borderRadius:8,background:'currentColor',opacity:.55,marginTop:18}}/><div style={{height:7,width:'68%',borderRadius:8,background:'currentColor',opacity:.35,marginTop:8}}/>
  </div>)}
 </div>;
}

function Graphic({scene,brand,source}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const n=Math.max(1,Math.round((scene.end-scene.start)*fps));
 const pro=scene.effect&&scene.effect!=='standard';
 const authority=scene.effect?.startsWith('authority-');
 const enter=interpolate(f,[0,scene.entryFrames||8],[0,1],clamp);
 const exit=interpolate(f,[Math.max(9,n-(scene.exitFrames||8)),n],[1,0],clamp);
 const pop=authority?spring({frame:f,fps,config:{damping:24,stiffness:105,mass:.95}}):pro?spring({frame:f,fps,config:{damping:13,stiffness:190,mass:.72}}):enter;
 const shake=pro&&!authority&&scene.kind==='word'&&f<9?Math.sin(f*2.4)*(9-f)*.42:0;
 const base={position:'absolute',left:90,right:180,top:authority?285:250,opacity:enter*exit,fontFamily:'VisionAnton',textTransform:'uppercase',lineHeight:1.03,textAlign:'left',overflowWrap:'anywhere'};
 const translateY=(1-enter)*(pro?34:55);
 const scale=authority?.96+pop*.04:scene.kind==='word'?(pro?.78+pop*.27:.88+enter*.12):scene.kind==='number'&&pro?.9+pop*.1:1;
 if(authority){
  const typed=scene.title.slice(0,Math.max(1,Math.floor(interpolate(f,[6,30],[0,scene.title.length],linear))));
  const checklist=scene.checklistItems||[];
  if(scene.variant==='storyboard'||scene.variant==='brand'||scene.variant==='comment'||scene.variant==='search'||scene.variant==='tool'||scene.variant==='before-after'){
   const light=!['brand','tool'].includes(scene.variant);
   return <div style={{position:'absolute',left:72,right:72,top:AUTHORITY_PANEL_TOP,height:authorityPanelHeight(scene,brand),opacity:enter*exit,translate:`0px ${Math.round((1-enter)*36)}px`,scale,transformOrigin:'center top'}}>
    <div style={{height:'100%',background:light?'#F7F3EA':'#0B100EF5',color:light?'#141713':'#fff',borderRadius:28,padding:'34px 42px',boxShadow:'0 30px 80px #0009',overflow:'hidden'}}>
     <div style={{display:'flex',justifyContent:'space-between',fontFamily:'VisionMontserrat',fontWeight:700,fontSize:22,letterSpacing:3,color:light?'#55584F':brand.accent}}><span>{scene.variant==='storyboard'?'STORYBOARD DA FALA':scene.variant==='brand'?'ASSINATURA DA MARCA':scene.variant==='search'?'COMANDO DA FALA':scene.variant==='tool'?'FERRAMENTA CITADA':scene.variant==='before-after'?'ANTES E DEPOIS DO PEDIDO':'COMENTÁRIO'}</span><span style={{display:'flex',alignItems:'center',gap:12}}><span style={{width:58,height:58,borderRadius:'50%',overflow:'hidden',border:`3px solid ${brand.accent}`,background:'#111',flex:'0 0 auto'}}><span style={{width:'100%',height:'100%',display:'flex',alignItems:'center',justifyContent:'center',background:brand.accent,color:'#10130F',fontFamily:'VisionAnton',fontSize:30}}>{(brand.name||'V').trim().charAt(0).toUpperCase()}</span></span><span>{brand.name?.toUpperCase()}</span></span></div>
     <div style={{height:3,background:brand.accent,margin:'20px 0 26px',width:`${interpolate(f,[4,26],[0,100],clamp)}%`}}/>
     {scene.variant==='search'?<div>
       <div style={{display:'flex',alignItems:'center',gap:18,background:'#fff',border:'3px solid #141713',borderRadius:999,padding:'22px 28px',boxShadow:'0 18px 42px #0002'}}><span style={{fontSize:44,lineHeight:1}}>⌕</span><span style={{fontFamily:'ui-monospace,Consolas,monospace',fontWeight:700,fontSize:40,lineHeight:1.15}}>{typed}<span style={{color:brand.accent}}>{typed.length<scene.title.length?'|':''}</span></span></div>
       {scene.subtitle&&<div style={{fontFamily:'VisionMontserrat',fontWeight:700,fontSize:32,marginTop:24}}>{scene.subtitle}</div>}<BigVisual scene={scene} brand={brand} light height={425} source={source}/>
      </div>:scene.variant==='tool'?<><div style={{display:'flex',gap:28,alignItems:'center'}}>
       <div style={{width:150,height:150,borderRadius:34,background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center',boxShadow:`0 24px 54px ${brand.accent}44`}}><WordIcon name="ai" size={86}/></div>
       <div><div style={{fontFamily:'VisionAnton',fontSize:92,lineHeight:1,textTransform:'uppercase'}}>{scene.title}</div>{scene.subtitle&&<div style={{fontFamily:'VisionMontserrat',fontWeight:700,fontSize:34,lineHeight:1.3,marginTop:16,color:'#DDE6DF'}}>{scene.subtitle}</div>}</div>
      </div><BigVisual scene={scene} brand={brand} height={425} source={source}/></>:scene.variant==='before-after'?<div>
       <div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:42,lineHeight:1.15}}>{scene.title}</div>
       <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:22,marginTop:28}}>{checklist.slice(0,2).map((item,i)=><div key={i} style={{minHeight:190,borderRadius:30,padding:'24px 22px',background:i?'#0B100E':'#FFFFFF',color:i?'#fff':'#141713',border:`3px solid ${i?brand.accent:'#141713'}`,transform:`rotate(${i?2:-2}deg)`,boxShadow:'0 24px 54px #0003',opacity:interpolate(f,[16+i*18,28+i*18],[0,1],clamp)}}><div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:22,letterSpacing:3,color:i?brand.accent:'#55584F'}}>{i?'DEPOIS':'ANTES'}</div><div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:34,lineHeight:1.25,marginTop:22}}>{item}</div></div>)}</div><BigVisual scene={scene} brand={brand} light height={390} source={source}/>
      </div>:scene.variant==='comment'?<div>
       <div style={{display:'flex',alignItems:'center',gap:18}}><div style={{width:64,height:64,borderRadius:'50%',background:brand.accent,display:'flex',alignItems:'center',justifyContent:'center',fontFamily:'VisionAnton',fontSize:34}}>{(brand.name||'V').trim().charAt(0).toUpperCase()}</div><div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:32}}>{brand.signature||brand.name}</div></div>
       <div style={{fontFamily:'VisionAnton',fontSize:104,lineHeight:1,textTransform:'uppercase',marginTop:28}}>{scene.title}</div>
       {scene.subtitle&&<div style={{fontFamily:'VisionMontserrat',fontWeight:700,fontSize:36,marginTop:18}}>{scene.subtitle}</div>}<BigVisual scene={scene} brand={brand} light height={425} source={source}/>
      </div>:scene.variant==='brand'?<div>
       <div style={{fontFamily:'VisionAnton',fontSize:88,lineHeight:1,color:brand.accent,textTransform:'uppercase'}}>{brand.name}</div>
       <div style={{display:'flex',gap:14,marginTop:24}}>{[brand.accent,'#FFFFFF','#202622'].map((color,i)=><div key={color} style={{width:92,height:64,borderRadius:14,background:color,border:'2px solid #FFFFFF55',opacity:interpolate(f,[12+i*8,22+i*8],[0,1],clamp)}}/>)}</div>
       <div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:34,marginTop:24}}>{brand.signature}</div>
       {checklist.length>0&&<div style={{marginTop:22,display:'grid',gap:10,fontFamily:'VisionMontserrat',fontSize:30,fontWeight:700}}>{checklist.map((item,i)=><div key={i} style={{opacity:interpolate(f,[24+i*12,34+i*12],[0,1],clamp)}}><span style={{color:brand.accent}}>✓</span> {item}</div>)}</div>}<BigVisual scene={scene} brand={brand} height={425} source={source}/>
      </div>:<div>
       <div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:48,lineHeight:1.12}}>{scene.title}</div>
       <div style={{display:'grid',gridTemplateColumns:`repeat(${Math.max(1,checklist.length)},1fr)`,gap:16,marginTop:30}}>{checklist.map((item,i)=><div key={i} style={{minHeight:150,border:'3px solid #141713',borderRadius:18,padding:'18px 16px',background:i%2?'#FFFFFF':'#EFE7D8',opacity:interpolate(f,[(scene.checklistDelayFrames||18)+i*(scene.checklistStepFrames||18),(scene.checklistDelayFrames||18)+i*(scene.checklistStepFrames||18)+12],[0,1],clamp),translate:`0px ${Math.round((1-interpolate(f,[(scene.checklistDelayFrames||18)+i*(scene.checklistStepFrames||18),(scene.checklistDelayFrames||18)+i*(scene.checklistStepFrames||18)+12],[0,1],clamp))*28)}px`}}><div style={{display:'flex',justifyContent:'space-between',alignItems:'center'}}><span style={{fontFamily:'VisionAnton',fontSize:34,color:brand.accent}}>{String(i+1).padStart(2,'0')}</span><span style={{width:52,height:52,borderRadius:16,background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center'}}><WordIcon name={sceneVisuals(scene)[i]?.[0]||'content'} size={34}/></span></div><div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:29,lineHeight:1.18,marginTop:14}}>{item}</div></div>)}</div><BigVisual scene={scene} brand={brand} light height={415} source={source}/>
      </div>}
    </div>
   </div>;
  }
  return <div style={{position:'absolute',left:72,right:72,top:AUTHORITY_PANEL_TOP,height:authorityPanelHeight(scene,brand),opacity:enter*exit,translate:`0px ${Math.round((1-enter)*36)}px`,scale,transformOrigin:'center top'}}>
   <div style={{height:'100%',background:scene.kind==='card'?'#F7F3EA':'#0B100EF2',color:scene.kind==='card'?'#141713':'#fff',borderRadius:28,padding:'34px 42px',boxShadow:'0 30px 80px #0009',backgroundImage:scene.kind==='card'?'repeating-linear-gradient(0deg,transparent 0 47px,#14171312 48px)':`repeating-linear-gradient(90deg,transparent 0 71px,${brand.accent}22 72px),repeating-linear-gradient(0deg,transparent 0 71px,${brand.accent}18 72px)`,overflow:'hidden',position:'relative'}}>
    <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',fontFamily:'VisionMontserrat',fontWeight:700,fontSize:22,letterSpacing:3,color:scene.kind==='card'?'#55584F':brand.accent}}>
     <span>{scene.kind==='card'?`PASSO ${String(scene.step||1).padStart(2,'0')}`:scene.kind==='number'?'NÚMERO DA FALA':'PONTO DA FALA'}</span><span>{brand.name?.toUpperCase()}</span>
    </div>
    <div style={{height:3,background:brand.accent,margin:'20px 0 26px',width:`${interpolate(f,[4,26],[0,100],clamp)}%`}}/>
    {scene.kind==='number'?
     <div style={{fontFamily:'VisionAnton',fontSize:190,lineHeight:.95,color:brand.accent}}>{Math.round(scene.value*interpolate(f,[0,18],[0,1],clamp))}{scene.suffix}</div>:
     <div style={{fontFamily:scene.kind==='card'?'VisionMontserrat':'VisionAnton',fontWeight:scene.kind==='card'?800:400,fontSize:scene.kind==='card'?58:Math.min(132,Math.max(78,880/Math.max(5,scene.title.length))),lineHeight:1.08,textTransform:scene.kind==='card'?'none':'uppercase',overflowWrap:'anywhere'}}>{scene.kind==='card'?typed:scene.title}<span style={{color:brand.accent}}>{scene.kind==='card'&&typed.length<scene.title.length?'|':''}</span></div>}
    {checklist.length>0&&visualKind(scene)!=='checklist-big'&&<div style={{marginTop:26,display:'grid',gap:12,fontFamily:'VisionMontserrat',fontSize:31,fontWeight:700}}>
     {checklist.map((item,i)=><div key={i} style={{opacity:interpolate(f,[(scene.checklistDelayFrames||18)+i*(scene.checklistStepFrames||10),(scene.checklistDelayFrames||18)+i*(scene.checklistStepFrames||10)+10],[0,1],clamp),display:'flex',gap:14,alignItems:'center',background:scene.kind==='card'?'#FFFFFF':'transparent',border:scene.kind==='card'?'2px solid #14171322':'none',borderRadius:999,padding:scene.kind==='card'?'8px 16px 8px 8px':'0',width:'fit-content',maxWidth:'100%'}}><span style={{width:34,height:34,borderRadius:'50%',background:brand.accent,color:'#10130F',display:'flex',alignItems:'center',justifyContent:'center',fontSize:23}}>✓</span><span>{item}</span></div>)}
    </div>}
    <BigVisual scene={scene} brand={brand} light={scene.kind==='card'} height={scene.kind==='card'?390:425} source={source}/>{scene.kind==='card'&&<div style={{marginTop:20,display:'flex',justifyContent:'space-between',borderTop:'2px dashed #14171355',paddingTop:16,fontFamily:'VisionMontserrat',fontSize:22,letterSpacing:2,color:'#55584F'}}><span>TOTAL</span><span>{scene.title.trim().split(/\s+/).length} PALAVRAS DA FALA</span></div>}
   </div>
  </div>;
 }
 return <div style={{...base,translate:`${shake}px ${Math.round(translateY)}px`,scale,transformOrigin:'left center'}}>
 {scene.kind==='card'?
  <div style={{background:'#101614F5',border:`3px solid ${brand.accent}`,padding:'32px 36px',borderRadius:26,boxShadow:'0 24px 60px #0008'}}>
   <div style={{display:'flex',alignItems:'center',gap:24}}>
    {authority?<div style={{flex:'0 0 auto',width:92,height:92,border:`2px solid ${brand.accent}`,borderRadius:'50%',display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',color:brand.accent,fontFamily:'VisionMontserrat'}}><span style={{fontSize:17,fontWeight:700,letterSpacing:2}}>PASSO</span><span style={{fontFamily:'VisionAnton',fontSize:38,lineHeight:1}}>{String(scene.step||1).padStart(2,'0')}</span></div>:pro&&<CheckMark accent={brand.accent} progress={interpolate(f,[4,16],[0,1],clamp)}/>}
    <div style={{flex:1}}>
     <div style={{height:8,width:`${interpolate(f,[0,14],[0,100],clamp)}%`,maxWidth:150,background:brand.accent,marginBottom:22,borderRadius:8}}/>
     {authority&&<div style={{color:brand.accent,fontFamily:'VisionMontserrat',fontWeight:700,fontSize:22,letterSpacing:3,marginBottom:12}}>PONTO DA FALA</div>}<div style={{color:'white',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:authority?50:54,lineHeight:1.16}}>{scene.title.toLowerCase()}</div>
    </div>
   </div>
  </div>:
 scene.kind==='number'?
  <div style={{background:brand.accent,color:'#0A100B',borderRadius:24,padding:'24px 36px',boxShadow:authority?'0 24px 60px #0009':pro?`0 0 0 4px #0A100B,0 18px 46px ${brand.accent}55`:'none'}}>
   <div style={{fontSize:190,lineHeight:.95}}>{Math.round(scene.value*interpolate(f,[0,18],[0,1],clamp))}{scene.suffix}</div>
   <div style={{height:12,width:`${interpolate(f,[0,18],[0,100],clamp)}%`,background:'#101710',borderRadius:8}}/>
  </div>:
  <span style={{fontSize:authority?Math.min(118,Math.max(72,760/Math.max(5,scene.title.length))):Math.min(170,Math.max(84,1000/Math.max(5,scene.title.length))),color:brand.accent,background:'#080D0BEB',padding:'14px 26px',boxDecorationBreak:'clone',WebkitBoxDecorationBreak:'clone',border:authority?`1px solid ${brand.accent}99`:pro?`3px solid ${brand.accent}`:'none',borderRadius:pro?18:0,textShadow:authority?'0 3px 0 #000':pro?`0 3px 0 #000,0 0 24px ${brand.accent}66`:'0 2px 0 #000'}}>{scene.title}</span>}
 </div>;
}

function HookTitle({scene,brand}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const n=Math.max(1,Math.round((scene.end-scene.start)*fps));
 const pop=spring({frame:f,fps,config:{damping:12,stiffness:205,mass:.78}});
 const enter=interpolate(f,[0,6],[0,1],clamp);
 const exit=interpolate(f,[Math.max(10,n-7),n],[1,0],clamp);
 const flash=interpolate(f,[0,2,scene.flashFrames||5],[0,.34,0],linear);
 const words=scene.title.split(/\s+/).filter(Boolean);
 const highlight=words.reduce((best,word,i)=>word.replace(/[^\p{L}\p{N}]/gu,'').length>words[best].replace(/[^\p{L}\p{N}]/gu,'').length?i:best,0);
 return <>
  <AbsoluteFill style={{background:'#fff',opacity:flash,pointerEvents:'none'}}/>
  <div style={{position:'absolute',left:90,right:180,top:205,opacity:enter*exit,translate:`0px ${Math.round((1-enter)*42)}px`,scale:.82+pop*.18,transformOrigin:'left top'}}>
   <div style={{height:10,width:`${interpolate(f,[2,14],[0,100],clamp)}%`,maxWidth:220,background:brand.accent,borderRadius:10,marginBottom:24,boxShadow:`0 0 22px ${brand.accent}88`}}/>
   <div style={{fontFamily:'VisionAnton',fontSize:words.join(' ').length>28?82:104,lineHeight:1.02,textTransform:'uppercase',color:'#fff',background:'#080D0BD9',border:`3px solid ${brand.accent}`,borderRadius:24,padding:'24px 30px',boxShadow:'0 24px 60px #0009',overflowWrap:'anywhere'}}>
    {words.map((word,i)=><span key={i} style={{color:i===highlight?brand.accent:'#fff'}}>{i?' ':''}{word}</span>)}
   </div>
  </div>
 </>;
}

function CinematicFrame({brand}){
 const f=useCurrentFrame();
 const enter=interpolate(f,[0,18],[0,1],clamp);
 const bar=54*enter;
 const corner={position:'absolute',width:54,height:54,borderColor:brand.accent,borderStyle:'solid',opacity:.82};
 return <AbsoluteFill style={{pointerEvents:'none'}}>
  <div style={{position:'absolute',left:0,right:0,top:0,height:bar,background:'#050807'}}/>
  <div style={{position:'absolute',left:0,right:0,bottom:0,height:bar,background:'#050807'}}/>
  <div style={{...corner,left:54,top:92,borderWidth:'3px 0 0 3px'}}/>
  <div style={{...corner,right:54,top:92,borderWidth:'3px 3px 0 0'}}/>
  <div style={{...corner,left:54,bottom:92,borderWidth:'0 0 3px 3px'}}/>
  <div style={{...corner,right:54,bottom:92,borderWidth:'0 3px 3px 0'}}/>
 </AbsoluteFill>;
}

function AuthorityOpening({scene,brand,source=null}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const n=Math.max(1,Math.round((scene.end-scene.start)*fps));
 const enter=interpolate(f,[2,20],[0,1],clamp);
 const exit=interpolate(f,[Math.max(24,n-12),n],[1,0],clamp);
 const words=scene.title.split(/\s+/).filter(Boolean);
 const highlight=words.reduce((best,word,i)=>word.replace(/[^\p{L}\p{N}]/gu,'').length>words[best].replace(/[^\p{L}\p{N}]/gu,'').length?i:best,0);
 const outline=words[highlight]||'';
 return <div style={{position:'absolute',left:0,right:0,top:54,height:authorityPanelHeight(scene,brand),opacity:enter*exit,translate:`0px ${Math.round((1-enter)*-44)}px`,background:'#0B100EF4',backgroundImage:`repeating-linear-gradient(90deg,transparent 0 89px,${brand.accent}20 90px),repeating-linear-gradient(0deg,transparent 0 89px,${brand.accent}16 90px)`,overflow:'hidden',boxShadow:'0 28px 70px #0008'}}>
  <div style={{position:'absolute',left:-20,top:42,fontFamily:'VisionAnton',fontSize:158,lineHeight:.9,textTransform:'uppercase',color:'transparent',WebkitTextStroke:`2px ${brand.accent}55`,whiteSpace:'nowrap'}}>{outline} {outline}</div>
  <div style={{position:'relative',padding:'64px 90px 0'}}>
   <div style={{display:'flex',alignItems:'center',gap:18,marginBottom:24}}>
    <div style={{height:4,width:`${interpolate(f,[6,28],[0,100],clamp)}%`,maxWidth:170,background:brand.accent}}/>
    <div style={{fontFamily:'VisionMontserrat',fontWeight:700,fontSize:23,letterSpacing:4,color:'#fff'}}>AUTORIDADE EDITORIAL</div>
   </div>
   <div style={{fontFamily:'VisionAnton',fontSize:words.join(' ').length>28?88:108,lineHeight:1.02,textTransform:'uppercase',color:'#fff',overflowWrap:'anywhere'}}>
    {words.map((word,i)=><span key={i} style={i===highlight?{color:brand.accent,fontFamily:"Georgia,'Times New Roman',serif",fontStyle:'italic',textTransform:'lowercase',letterSpacing:0}:{color:'#fff'}}>{i?' ':''}{word}</span>)}
   </div>
   {(brand.name||brand.signature)&&<div style={{marginTop:28,display:'inline-flex',gap:14,alignItems:'center',background:'#F7F3EA',color:'#141713',borderRadius:999,padding:'14px 24px',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:30}}><span style={{width:14,height:14,borderRadius:'50%',background:brand.accent}}/>{[brand.name,brand.signature].filter(Boolean).join('  ·  ')}</div>}<div style={{maxWidth:900}}><BigVisual scene={{...scene,kind:'authority-opening'}} brand={brand} height={415} source={source}/></div>
  </div>
 </div>;
}

function BrandIntro({brand,cinematic=false}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const enter=interpolate(f,[10,22],[0,1],clamp);
 const exit=interpolate(f,[82,96],[1,0],clamp);
 const label=[brand.name,brand.signature].filter(Boolean).join('  ·  ');
 if(!label)return null;
 return <div style={{position:'absolute',left:90,bottom:cinematic?610:590,opacity:enter*exit,translate:`${Math.round((1-enter)*-36)}px 0px`,background:'#080D0BD9',border:`${cinematic?1:2}px solid ${brand.accent}`,borderRadius:999,padding:'12px 22px',color:'#fff',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:30,letterSpacing:.2,maxWidth:760,overflowWrap:'anywhere'}}>
  <span style={{color:brand.accent}}>●</span> {label}
 </div>;
}

function CtaPill({brand}){
 const f=useCurrentFrame();
 const enter=interpolate(f,[0,14],[0,1],clamp);
 return <div style={{position:'absolute',right:90,bottom:292,opacity:enter,translate:`0px ${Math.round((1-enter)*28)}px`,background:brand.accent,color:'#10130F',borderRadius:999,padding:'16px 26px',fontFamily:'VisionMontserrat',fontWeight:900,fontSize:32,boxShadow:'0 22px 54px #0008'}}>● {brand.ctaPill||brand.cta}</div>;
}
function ProgressBar({duration,accent}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const width=Math.min(100,Math.max(0,f/Math.max(1,duration*fps)*100));
 return <div style={{position:'absolute',left:0,right:0,bottom:0,height:10,background:'#ffffff22'}}>
  <div style={{height:'100%',width:`${width}%`,background:accent,boxShadow:`0 0 16px ${accent}`}}/>
 </div>;
}

function Captions({pages,accent,clean=false}){
 const frame=useCurrentFrame(),{fps}=useVideoConfig(),ms=frame/fps*1000;
 const group=pages.find(g=>ms>=g[0].startMs&&ms<g.at(-1).endMs);
 if(!group)return null;
 return <div style={{position:'absolute',left:90,right:180,bottom:clean?148:380,textAlign:'center',fontFamily:'VisionMontserrat',fontWeight:clean?700:800,fontSize:clean?55:64,lineHeight:1.18,color:'#fff',textShadow:'0 4px 4px #000,0 0 14px #000',background:clean?'#080D0BB8':'#080D0BD9',borderRadius:18,padding:clean?'16px 22px':'20px 24px',overflowWrap:'anywhere'}}>
 {group.map((w,i)=><span key={i} style={{color:ms>=w.startMs&&ms<w.endMs?accent:'#fff',display:'inline'}}>{i?' ':''}{w.text.toLowerCase()}</span>)}
 </div>;
}

function EndCard({brand,cinematic=false,scenes=[],duration=1,source=null}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const alpha=interpolate(f,[0,8],[0,1],clamp);
 const item=(delay)=>{const p=spring({frame:Math.max(0,f-delay),fps,config:{damping:16,stiffness:150,mass:.8}});return {opacity:interpolate(f,[delay,delay+8],[0,1],clamp),translate:`0px ${Math.round((1-p)*44)}px`,scale:.94+p*.06};};
 return <AbsoluteFill style={{background:cinematic?'linear-gradient(180deg,#050807F2,#101614F5)':'#0B100EEB',opacity:alpha,justifyContent:'center',padding:'90px 180px 360px 90px',color:'white'}}>
  <div style={{height:10,width:180,background:brand.accent,borderRadius:10,marginBottom:38,...item(0)}}/>
  {brand.logo&&<Img src={brand.logo} style={{width:160,height:160,objectFit:'contain',marginBottom:40,...item(4)}}/>}
  <div style={{fontFamily:'VisionAnton',fontSize:cinematic?96:110,lineHeight:1,color:brand.accent,overflowWrap:'anywhere',...item(8)}}>{brand.name.toUpperCase()}</div>
  {brand.cta&&cinematic?<div style={{marginTop:46,background:'#F7F3EA',color:'#141713',borderRadius:28,padding:'30px 34px',boxShadow:'0 24px 60px #0008',...item(16)}}>
   <div style={{display:'flex',gap:18,alignItems:'center'}}><div style={{width:58,height:58,borderRadius:'50%',background:brand.accent,display:'flex',alignItems:'center',justifyContent:'center',fontFamily:'VisionAnton',fontSize:30}}>{(brand.name||'V').trim().charAt(0).toUpperCase()}</div><div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:30}}>{brand.signature||brand.name}</div></div>
   <div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:54,lineHeight:1.16,marginTop:24}}>{brand.cta}</div>
  </div>:brand.cta&&<div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:60,lineHeight:1.2,marginTop:42,...item(16)}}>{brand.cta}</div>}
  {brand.signature&&!cinematic&&<div style={{fontFamily:'VisionMontserrat',fontWeight:600,fontSize:34,marginTop:24,...item(24)}}>{brand.signature}</div>}
  {cinematic&&<div style={{marginTop:54,...item(26)}}>
   <div style={{fontFamily:'VisionMontserrat',fontWeight:700,fontSize:24,letterSpacing:3,color:'#FFFFFF',marginBottom:18}}>LINHA DO TEMPO DA EDIÇÃO</div>
   <div style={{position:'relative',height:76,background:'#FFFFFF2E',border:`2px solid ${brand.accent}99`,borderRadius:16,overflow:'hidden',boxShadow:'0 18px 42px #0008'}}>
    {scenes.map((scene,i)=><div key={scene.id} style={{position:'absolute',left:`${scene.start/Math.max(1,duration)*100}%`,width:`${Math.max(3,(scene.end-scene.start)/Math.max(1,duration)*100)}%`,top:12+i%2*28,height:20,borderRadius:10,background:brand.accent,opacity:1,boxShadow:`0 0 18px ${brand.accent}88`}}/>)}
    <div style={{position:'absolute',left:`${interpolate(f,[20,48],[0,100],clamp)}%`,top:0,bottom:0,width:6,background:'#fff',boxShadow:'0 0 16px #FFFFFF'}}/>
   </div>
  </div>}{cinematic&&<div style={{marginTop:34,...item(34)}}><BigVisual scene={{title:'me segue aqui eu ensino na prática',variant:'comment'}} brand={brand} height={425} source={source}/></div>}
 </AbsoluteFill>;
}

export function VisionPro({source='input.mp4',scenes=[],hookScene=null,progressBar=false,brandIntro=false,cinematic=false,captionStyle='standard',pages=[],duration=1,brand={accent:'#D7FF62',name:'VISION'},grade='none',burnCaptions=true}){
 const {fps}=useVideoConfig();
 return <AbsoluteFill style={{background:'#0B100E'}}>
  <Footage source={source} scenes={scenes} hookScene={hookScene} grade={grade} cinematic={cinematic} brand={brand}/>
  <AbsoluteFill style={{background:'linear-gradient(180deg,#0008 0%,transparent 35%,transparent 55%,#0009 100%)',pointerEvents:'none'}}/>
  {cinematic&&<CinematicFrame brand={brand}/>}
  {hookScene&&<Sequence name={(cinematic?'Abertura: ':'Gancho: ')+hookScene.title} from={Math.round(hookScene.start*fps)} durationInFrames={Math.max(1,Math.round(hookScene.end*fps)-Math.round(hookScene.start*fps))} layout="none">{cinematic?<AuthorityOpening scene={hookScene} brand={brand} source={source}/>:<HookTitle scene={hookScene} brand={brand}/>}</Sequence>}
  {scenes.map(scene=><Sequence key={scene.id} name={scene.kind+': '+scene.title} from={Math.round(scene.start*fps)} durationInFrames={Math.max(1,Math.round(scene.end*fps)-Math.round(scene.start*fps))} layout="none"><Graphic scene={scene} brand={brand} source={source}/></Sequence>)}
  {brandIntro&&duration>3&&<Sequence name="Assinatura inicial" from={cinematic?75:0} durationInFrames={Math.min(Math.round(duration*fps)-(cinematic?75:0),105)} layout="none"><BrandIntro brand={brand} cinematic={cinematic}/></Sequence>}
  {burnCaptions&&<Captions pages={pages} accent={brand.accent} clean={captionStyle==='clean'}/>}
  {(brand.cta||brand.signature)&&duration>2&&<Sequence name="Assinatura e chamada" from={Math.max(0,Math.round((duration-1.3)*fps))}><EndCard brand={brand} cinematic={cinematic} scenes={scenes} duration={duration} source={source}/></Sequence>}
  {cinematic&&brand.cta&&duration>9&&<Sequence name="CTA em pill" from={Math.round((duration-7.7)*fps)} durationInFrames={Math.round(6.4*fps)} layout="none"><CtaPill brand={brand}/></Sequence>}
  {progressBar&&<ProgressBar duration={duration} accent={brand.accent}/>}
 </AbsoluteFill>;
}
