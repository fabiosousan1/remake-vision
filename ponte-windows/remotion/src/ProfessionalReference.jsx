import React from 'react';
import {AbsoluteFill, Sequence, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring} from 'remotion';
import {Video} from '@remotion/media';
import {loadFont} from '@remotion/fonts';

loadFont({family:'N1Montserrat',url:staticFile('fonts/Montserrat.ttf'),weight:'100 900'});
const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp'};

export function captionPages(captions=[]){
  const pages=[];let group=[];
  for(const caption of captions){
    if(!caption.text||!Number.isFinite(caption.startMs)||caption.endMs<=caption.startMs)continue;
    const chars=group.reduce((n,w)=>n+w.text.length+1,0);
    if(group.length&&(group.length>=3||chars+caption.text.length>24||caption.startMs-group.at(-1).endMs>420||caption.endMs-group[0].startMs>1600||/[.!?]$/.test(group.at(-1).text))){pages.push(group);group=[];}
    group.push(caption);
  }
  if(group.length)pages.push(group);
  return pages;
}

function GridBackground({accent}){
  const frame=useCurrentFrame();
  return <AbsoluteFill style={{background:'#bfc1be'}}>
    <AbsoluteFill style={{background:`radial-gradient(ellipse 110% 70% at 18% 82%,${accent} 0%,${accent}ee 30%,${accent}44 65%,transparent 88%)`,scale:1.03+Math.sin(frame/150)*.012}}/>
    <AbsoluteFill style={{background:'radial-gradient(ellipse at 54% 30%,transparent 25%,#00000022 100%)'}}/>
    <svg width="1080" height="1920" style={{position:'absolute',inset:0,opacity:.25,maskImage:'radial-gradient(ellipse at 48% 48%,#000 20%,transparent 82%)'}}>
      <defs><pattern id="n1-professional-grid" width="48" height="48" patternUnits="userSpaceOnUse"><path d="M 48 0 L 0 0 0 48" fill="none" stroke="#30342d" strokeWidth="1.2"/></pattern></defs>
      <rect width="1080" height="1920" fill="url(#n1-professional-grid)"/>
    </svg>
  </AbsoluteFill>;
}

function HandDrawnArrow(){
  return <svg width="190" height="170" viewBox="0 0 190 170" style={{position:'absolute',left:265,top:663,rotate:'-5deg'}}>
    <path d="M28 140 C15 65 80 77 65 117 C52 144 26 99 66 68 C96 42 122 59 149 27 M120 25 L151 25 L148 57" fill="none" stroke="#252721" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>;
}

function Scissors(){
  return <svg width="66" height="66" viewBox="0 0 66 66" style={{rotate:'-17deg'}}><g fill="none" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round"><circle cx="14" cy="46" r="9"/><circle cx="35" cy="53" r="9"/><path d="M18 39 L52 7 M32 43 L15 9 M25 33 L43 16"/></g></svg>;
}

function SourceWindow({source,raw,accent,zoom,phone,rect}){
  const frame=useCurrentFrame(),{fps}=useVideoConfig();
  const entrance=spring({frame:frame-(raw?5:0),fps,config:{damping:23,stiffness:150}});
  return <div style={{position:'absolute',left:rect.x,top:rect.y,width:rect.width,height:rect.height,
    borderRadius:rect.radius,border:raw?'2px solid #3e4533':'2px solid #f4f5edcc',background:'#c7cec4',overflow:'hidden',
    boxShadow:raw?'0 20px 36px #00000030':'0 35px 70px #00000055',
    translate:`0px ${(1-entrance)*(raw?22:36)}px`,scale:raw?1:.98+.02*entrance}}>
    <Video name={raw?'Vídeo bruto sincronizado':'Vídeo principal editado'} src={staticFile(source)} muted={raw} objectFit="cover"
      style={{width:'100%',height:'100%',scale:raw?1:zoom,filter:raw?'none':'contrast(1.045) saturate(1.035)'}}/>
    {!raw&&phone&&<>
      <div style={{position:'absolute',inset:0,border:'19px solid #f8f9f5',borderRadius:35,pointerEvents:'none'}}/>
      <div style={{position:'absolute',left:19,right:19,top:19,height:52,background:'#f8f9f5',display:'flex',alignItems:'center',justifyContent:'center',fontSize:19,letterSpacing:4,fontWeight:800,color:'#33382c'}}>PRÉVIA</div>
      <div style={{position:'absolute',left:19,right:19,bottom:19,height:78,background:'#f8f9f5',display:'flex',alignItems:'center',justifyContent:'space-around',color:'#33382c'}}>
        <svg width="30" height="30" viewBox="0 0 30 30"><path d="M4 13 L15 4 L26 13 V26 H18 V18 H12 V26 H4 Z" fill="none" stroke="currentColor" strokeWidth="2.5"/></svg>
        <div style={{width:29,height:29,border:'2.5px solid currentColor',borderRadius:7,display:'grid',placeItems:'center',fontSize:23}}>+</div>
        <svg width="30" height="30" viewBox="0 0 30 30"><circle cx="15" cy="10" r="5" fill="none" stroke="currentColor" strokeWidth="2.5"/><path d="M5 27 C5 15 25 15 25 27" fill="none" stroke="currentColor" strokeWidth="2.5"/></svg>
      </div>
      <div style={{position:'absolute',right:32,bottom:122,display:'flex',flexDirection:'column',gap:18,color:'#fff',fontSize:38,textShadow:'0 2px 8px #0009'}}>♡<span style={{fontSize:34}}>＋</span></div>
    </>}
    {!raw&&<div style={{position:'absolute',height:2,left:32,right:32,bottom:0,background:accent,opacity:.8}}/>}
  </div>;
}

function BottomCaptions({captions,position}){
  const frame=useCurrentFrame(),{fps}=useVideoConfig();
  const pages=React.useMemo(()=>captionPages(captions),[captions]);
  const page=pages.find(group=>frame*1000/fps>=group[0].startMs&&frame*1000/fps<group.at(-1).endMs+70);
  if(!page)return null;
  const text=page.map(w=>w.text.trim()).join(' ').toUpperCase();
  const enter=interpolate(frame,[page[0].startMs*fps/1000,page[0].startMs*fps/1000+3],[.96,1],clamp);
  return <div style={{position:'absolute',left:position.left,right:position.right,top:position.top,minHeight:190,display:'flex',alignItems:'flex-start',justifyContent:'center',textAlign:'center',
    fontSize:text.length>24?64:82,fontWeight:900,lineHeight:1.08,letterSpacing:-2,color:'#fff',WebkitTextStroke:'2px #262a1d',paintOrder:'stroke fill',
    textShadow:'0 3px 0 #24271b,0 6px 12px #0007',scale:enter,overflowWrap:'anywhere'}}>{text}</div>;
}

function ChatArtwork({accent}){
  return <svg viewBox="0 0 500 350" style={{width:410,height:287}}>
    <rect x="82" y="55" width="310" height="198" rx="35" fill="#151812"/>
    <path d="M124 242 L110 309 L195 247" fill="#151812"/>
    <rect x="125" y="102" width="203" height="17" rx="8" fill={accent}/>
    <rect x="125" y="141" width="151" height="15" rx="7" fill="#e9ece4"/>
    <rect x="125" y="180" width="181" height="15" rx="7" fill="#e9ece4"/>
    <path d="M375 25 L389 57 L423 70 L389 83 L375 117 L362 83 L329 70 L362 57 Z" fill={accent}/>
  </svg>;
}

function GraphicLayers({captions,accent,cycleSeconds,graphics=true,rect,topicText}){
  const frame=useCurrentFrame(),{fps}=useVideoConfig(),seconds=frame/fps;
  const phase=(seconds%cycleSeconds)/cycleSeconds;
  const pages=React.useMemo(()=>captionPages(captions),[captions]);
  const page=pages.find(g=>seconds*1000>=g[0].startMs&&seconds*1000<g.at(-1).endMs+100)||[];
  const words=page.map(w=>w.text.trim());
  const key=words.reduce((best,w)=>w.length>best.length?w:best,'');
  const topic=phase>=.12&&phase<.22;
  const local=Math.max(0,frame-Math.floor(seconds/cycleSeconds)*cycleSeconds*fps-.12*cycleSeconds*fps);
  const enter=spring({frame:local,fps,config:{damping:19,stiffness:155}});
  return <>
    {graphics&&topic&&<div style={{position:'absolute',left:rect.x,top:rect.y,width:rect.width,height:rect.height,borderRadius:rect.radius,background:'#f5f5f0',boxShadow:'0 30px 65px #0005',
      display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',overflow:'hidden',scale:.88+.12*enter,opacity:Math.min(1,enter)}}>
      <div style={{color:'#252a1d',fontSize:70,fontWeight:900,lineHeight:.98,textAlign:'center',padding:'0 34px',overflowWrap:'anywhere'}}>{topicText||words.join(' ')||'Sua mensagem'}</div>
      <div style={{translate:`0px ${Math.sin(frame/18)*9}px`,rotate:'-5deg',marginTop:36}}><ChatArtwork accent={accent}/></div>
    </div>}
    {graphics&&phase>.27&&phase<.59&&key&&<div style={{position:'absolute',left:514,right:66,top:980,textAlign:'center',fontSize:49,fontWeight:900,color:accent,
      textShadow:'0 3px 9px #000',scale:interpolate(frame%Math.max(1,Math.round(cycleSeconds*fps)),[.27*cycleSeconds*fps,.29*cycleSeconds*fps],[.9,1],clamp)}}>{key}</div>}
    {graphics&&phase>.34&&phase<.53&&[0,1,2,3,4].map(index=><div key={index} style={{position:'absolute',left:870+Math.sin(frame/25+index)*30,
      top:1240-((frame+index*27)%150)*2.2,fontSize:28+index*4,color:index%2?'#fff':accent,opacity:.65,textShadow:'0 3px 8px #0008',rotate:`${Math.sin(frame/20+index)*15}deg`}}>♥</div>)}
  </>;
}

export function ProfessionalReference({source='input.mp4',captions=[],duration=12,template={}}){
  const frame=useCurrentFrame(),{fps}=useVideoConfig();
  const accent=template.accent||'#D4E900',cycleSeconds=Math.max(6,template.cycleSeconds||26.4),phase=((frame/fps)%cycleSeconds)/cycleSeconds;
  const phone=phase>.65&&phase<.94;
  const hero=template.layout?.hero||{x:477,y:337,width:560,height:1000,radius:36};
  const raw=template.layout?.raw||{x:94,y:852,width:380,height:680,radius:0};
  const captionPosition=template.layout?.captions||{left:86,right:62,top:1352};
  const zoom=template.zoom===false?1:1+Math.min(.045,Math.max(.012,template.zoomStrength||.025))*(.5-.5*Math.cos(frame/fps*Math.PI*2/5));
  return <AbsoluteFill style={{fontFamily:(template.fontFamily||'N1Montserrat')+', sans-serif',overflow:'hidden'}}>
    <Sequence name="Fundo, brilho e grade" durationInFrames={Math.max(1,Math.ceil(duration*fps))} premountFor={fps}><GridBackground accent={accent}/></Sequence>
    <Sequence name="Fonte sincronizada e montagem" durationInFrames={Math.max(1,Math.ceil(duration*fps))} premountFor={fps}>
      <SourceWindow source={source} raw={false} accent={accent} zoom={zoom} phone={phone} rect={hero}/>
      <SourceWindow source={source} raw accent={accent} zoom={1} phone={false} rect={raw}/>
      <GraphicLayers captions={captions} accent={accent} cycleSeconds={cycleSeconds} graphics={template.graphics!==false} rect={hero} topicText={template.topicText}/>
      <BottomCaptions captions={captions} position={captionPosition}/>
    </Sequence>
    <Sequence name="Rótulos e setas" durationInFrames={Math.max(1,Math.ceil(duration*fps))} premountFor={fps}>
      <HandDrawnArrow/>
      <div style={{position:'absolute',left:478,top:249,display:'flex',gap:13,alignItems:'center',color:'#252721',fontSize:36,fontWeight:600}}><Scissors/>{template.title||'Sua edição'}</div>
      <div style={{position:'absolute',left:94,top:1540,fontSize:32,fontWeight:500,color:'#30342a'}}>Bruto</div>
      <div style={{position:'absolute',right:63,bottom:54,fontSize:22,fontWeight:900,color:'#fff',letterSpacing:1.8,textAlign:'right',textShadow:'0 1px 4px #0004'}}>{template.brand||'REMAKE VISION'}<div style={{fontSize:13,fontWeight:600,letterSpacing:3,marginTop:3}}>N1 STUDIO</div></div>
    </Sequence>
  </AbsoluteFill>;
}
