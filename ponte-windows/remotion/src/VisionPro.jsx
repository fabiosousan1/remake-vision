import React from 'react';
import {AbsoluteFill,Sequence,OffthreadVideo,Img,staticFile,useCurrentFrame,useVideoConfig,interpolate,Easing,spring} from 'remotion';
import {loadFont} from '@remotion/fonts';
loadFont({family:'VisionAnton',url:staticFile('fonts/Anton.ttf'),weight:'400'});
loadFont({family:'VisionMontserrat',url:staticFile('fonts/Montserrat.ttf'),weight:'100 900'});
const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp',easing:Easing.bezier(.2,.8,.2,1)};
const linear={extrapolateLeft:'clamp',extrapolateRight:'clamp'};

function Footage({source,scenes,hookScene,grade}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const all=hookScene?[hookScene,...scenes]:scenes;
 const scene=all.find(s=>f>=Math.round(s.start*fps)&&f<Math.round(s.end*fps));
 const local=scene?f-Math.round(scene.start*fps):0;
 const end=scene?Math.max(1,Math.round((scene.end-scene.start)*fps)):20;
 const entry=scene?.entryFrames||8,exit=scene?.exitFrames||8;
 const zoom=scene?interpolate(local,[0,entry,Math.max(entry+1,end-exit),end],[1,scene.zoom,scene.zoom,1],clamp):1;
 return <AbsoluteFill style={{overflow:'hidden',background:'#0B100E'}}>
  <OffthreadVideo src={staticFile(source)} style={{width:'100%',height:'100%',objectFit:'cover',scale:zoom,transformOrigin:'50% 38%',filter:grade}}/>
 </AbsoluteFill>;
}

function CheckMark({accent,progress}){
 const dash=interpolate(progress,[0,1],[90,0],linear);
 return <svg width="76" height="76" viewBox="0 0 76 76" style={{flex:'0 0 auto'}}>
  <circle cx="38" cy="38" r="32" fill="none" stroke={accent} strokeWidth="5" opacity=".9"/>
  <path d="M22 39 L34 51 L56 26" fill="none" stroke={accent} strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="90" strokeDashoffset={dash}/>
 </svg>;
}

function Graphic({scene,brand}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const n=Math.max(1,Math.round((scene.end-scene.start)*fps));
 const pro=scene.effect&&scene.effect!=='standard';
 const enter=interpolate(f,[0,scene.entryFrames||8],[0,1],clamp);
 const exit=interpolate(f,[Math.max(9,n-(scene.exitFrames||8)),n],[1,0],clamp);
 const pop=pro?spring({frame:f,fps,config:{damping:13,stiffness:190,mass:.72}}):enter;
 const shake=pro&&scene.kind==='word'&&f<9?Math.sin(f*2.4)*(9-f)*.42:0;
 const base={position:'absolute',left:90,right:180,top:250,opacity:enter*exit,fontFamily:'VisionAnton',textTransform:'uppercase',lineHeight:1.03,textAlign:'left',overflowWrap:'anywhere'};
 const translateY=(1-enter)*(pro?34:55);
 const scale=scene.kind==='word'?(pro?.78+pop*.27:.88+enter*.12):scene.kind==='number'&&pro?.9+pop*.1:1;
 return <div style={{...base,translate:`${shake}px ${Math.round(translateY)}px`,scale,transformOrigin:'left center'}}>
 {scene.kind==='card'?
  <div style={{background:'#101614F5',border:`3px solid ${brand.accent}`,padding:'32px 36px',borderRadius:26,boxShadow:'0 24px 60px #0008'}}>
   <div style={{display:'flex',alignItems:'center',gap:24}}>
    {pro&&<CheckMark accent={brand.accent} progress={interpolate(f,[4,16],[0,1],clamp)}/>}
    <div style={{flex:1}}>
     <div style={{height:8,width:`${interpolate(f,[0,14],[0,100],clamp)}%`,maxWidth:150,background:brand.accent,marginBottom:22,borderRadius:8}}/>
     <div style={{color:'white',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:54,lineHeight:1.16}}>{scene.title.toLowerCase()}</div>
    </div>
   </div>
  </div>:
 scene.kind==='number'?
  <div style={{background:brand.accent,color:'#0A100B',borderRadius:24,padding:'24px 36px',boxShadow:pro?`0 0 0 4px #0A100B,0 18px 46px ${brand.accent}55`:'none'}}>
   <div style={{fontSize:190,lineHeight:.95}}>{Math.round(scene.value*interpolate(f,[0,18],[0,1],clamp))}{scene.suffix}</div>
   <div style={{height:12,width:`${interpolate(f,[0,18],[0,100],clamp)}%`,background:'#101710',borderRadius:8}}/>
  </div>:
  <span style={{fontSize:Math.min(170,Math.max(84,1000/Math.max(5,scene.title.length))),color:brand.accent,background:'#080D0BEB',padding:'14px 26px',boxDecorationBreak:'clone',WebkitBoxDecorationBreak:'clone',border:pro?`3px solid ${brand.accent}`:'none',borderRadius:pro?18:0,textShadow:pro?`0 3px 0 #000,0 0 24px ${brand.accent}66`:'0 2px 0 #000'}}>{scene.title}</span>}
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

function BrandIntro({brand}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const enter=interpolate(f,[10,22],[0,1],clamp);
 const exit=interpolate(f,[82,96],[1,0],clamp);
 const label=[brand.name,brand.signature].filter(Boolean).join('  ·  ');
 if(!label)return null;
 return <div style={{position:'absolute',left:90,bottom:590,opacity:enter*exit,translate:`${Math.round((1-enter)*-36)}px 0px`,background:'#080D0BD9',border:`2px solid ${brand.accent}`,borderRadius:999,padding:'12px 22px',color:'#fff',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:30,letterSpacing:.2,maxWidth:760,overflowWrap:'anywhere'}}>
  <span style={{color:brand.accent}}>●</span> {label}
 </div>;
}

function ProgressBar({duration,accent}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const width=Math.min(100,Math.max(0,f/Math.max(1,duration*fps)*100));
 return <div style={{position:'absolute',left:0,right:0,bottom:0,height:10,background:'#ffffff22'}}>
  <div style={{height:'100%',width:`${width}%`,background:accent,boxShadow:`0 0 16px ${accent}`}}/>
 </div>;
}

function Captions({pages,accent}){
 const frame=useCurrentFrame(),{fps}=useVideoConfig(),ms=frame/fps*1000;
 const group=pages.find(g=>ms>=g[0].startMs&&ms<g.at(-1).endMs);
 if(!group)return null;
 return <div style={{position:'absolute',left:90,right:180,bottom:380,textAlign:'center',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:64,lineHeight:1.18,color:'#fff',textShadow:'0 4px 4px #000,0 0 14px #000',background:'#080D0BD9',borderRadius:18,padding:'20px 24px',overflowWrap:'anywhere'}}>
 {group.map((w,i)=><span key={i} style={{color:ms>=w.startMs&&ms<w.endMs?accent:'#fff',display:'inline'}}>{i?' ':''}{w.text.toLowerCase()}</span>)}
 </div>;
}

function EndCard({brand}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 const alpha=interpolate(f,[0,8],[0,1],clamp);
 const item=(delay)=>{const p=spring({frame:Math.max(0,f-delay),fps,config:{damping:16,stiffness:150,mass:.8}});return {opacity:interpolate(f,[delay,delay+8],[0,1],clamp),translate:`0px ${Math.round((1-p)*44)}px`,scale:.94+p*.06};};
 return <AbsoluteFill style={{background:'#0B100EEB',opacity:alpha,justifyContent:'center',padding:'90px 180px 360px 90px',color:'white'}}>
  <div style={{height:10,width:180,background:brand.accent,borderRadius:10,marginBottom:38,...item(0)}}/>
  {brand.logo&&<Img src={brand.logo} style={{width:160,height:160,objectFit:'contain',marginBottom:40,...item(4)}}/>}
  <div style={{fontFamily:'VisionAnton',fontSize:110,lineHeight:1,color:brand.accent,overflowWrap:'anywhere',...item(8)}}>{brand.name.toUpperCase()}</div>
  {brand.cta&&<div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:60,lineHeight:1.2,marginTop:42,...item(16)}}>{brand.cta}</div>}
  {brand.signature&&<div style={{fontFamily:'VisionMontserrat',fontWeight:600,fontSize:34,marginTop:24,...item(24)}}>{brand.signature}</div>}
 </AbsoluteFill>;
}

export function VisionPro({source='input.mp4',scenes=[],hookScene=null,progressBar=false,brandIntro=false,pages=[],duration=1,brand={accent:'#D7FF62',name:'VISION'},grade='none',burnCaptions=true}){
 const {fps}=useVideoConfig();
 return <AbsoluteFill style={{background:'#0B100E'}}>
  <Footage source={source} scenes={scenes} hookScene={hookScene} grade={grade}/>
  <AbsoluteFill style={{background:'linear-gradient(180deg,#0008 0%,transparent 35%,transparent 55%,#0009 100%)',pointerEvents:'none'}}/>
  {hookScene&&<Sequence name={'Gancho: '+hookScene.title} from={Math.round(hookScene.start*fps)} durationInFrames={Math.max(1,Math.round(hookScene.end*fps)-Math.round(hookScene.start*fps))} layout="none"><HookTitle scene={hookScene} brand={brand}/></Sequence>}
  {scenes.map(scene=><Sequence key={scene.id} name={scene.kind+': '+scene.title} from={Math.round(scene.start*fps)} durationInFrames={Math.max(1,Math.round(scene.end*fps)-Math.round(scene.start*fps))} layout="none"><Graphic scene={scene} brand={brand}/></Sequence>)}
  {brandIntro&&duration>3&&<Sequence name="Assinatura inicial" from={0} durationInFrames={Math.min(Math.round(duration*fps),105)} layout="none"><BrandIntro brand={brand}/></Sequence>}
  {burnCaptions&&<Captions pages={pages} accent={brand.accent}/>}
  {(brand.cta||brand.signature)&&duration>2&&<Sequence name="Assinatura e chamada" from={Math.max(0,Math.round((duration-1.3)*fps))}><EndCard brand={brand}/></Sequence>}
  {progressBar&&<ProgressBar duration={duration} accent={brand.accent}/>}
 </AbsoluteFill>;
}
