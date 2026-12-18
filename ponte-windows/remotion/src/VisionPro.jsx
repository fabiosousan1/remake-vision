import React from 'react';
import {AbsoluteFill,Sequence,OffthreadVideo,Img,staticFile,useCurrentFrame,useVideoConfig,interpolate,Easing} from 'remotion';
import {loadFont} from '@remotion/fonts';
loadFont({family:'VisionAnton',url:staticFile('fonts/Anton.ttf'),weight:'400'});
loadFont({family:'VisionMontserrat',url:staticFile('fonts/Montserrat.ttf'),weight:'100 900'});
const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp',easing:Easing.bezier(.2,.8,.2,1)};
function Footage({source,scenes,grade}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();const scene=scenes.find(s=>f>=Math.round(s.start*fps)&&f<Math.round(s.end*fps));
 const local=scene?f-Math.round(scene.start*fps):0;const end=scene?Math.round((scene.end-scene.start)*fps):20;
 const zoom=scene?interpolate(local,[0,8,Math.max(9,end-8),end],[1,scene.zoom,scene.zoom,1],clamp):1;
 return <AbsoluteFill style={{overflow:'hidden'}}><OffthreadVideo src={staticFile(source)} style={{width:'100%',height:'100%',objectFit:'cover',scale:zoom,filter:grade}}/></AbsoluteFill>;
}
function Graphic({scene,brand}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();const n=Math.max(1,Math.round((scene.end-scene.start)*fps));
 const enter=interpolate(f,[0,8],[0,1],clamp),exit=interpolate(f,[Math.max(9,n-8),n],[1,0],clamp);
 const base={position:'absolute',left:90,right:180,top:250,opacity:enter*exit,fontFamily:'VisionAnton',textTransform:'uppercase',lineHeight:1.03,textAlign:'left',overflowWrap:'anywhere'};
 return <div style={{...base,translate:`0px ${Math.round((1-enter)*55)}px`,scale:scene.kind==='word'?.88+enter*.12:1}}>
 {scene.kind==='card'?<div style={{background:'#101614F5',border:`3px solid ${brand.accent}`,padding:'34px 38px',borderRadius:26,boxShadow:'0 24px 60px #0008'}}><div style={{height:8,width:70,background:brand.accent,marginBottom:24}}/><div style={{color:'white',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:54,lineHeight:1.16}}>{scene.title.toLowerCase()}</div></div>:
 scene.kind==='number'?<div style={{background:brand.accent,color:'#0A100B',borderRadius:24,padding:'24px 36px'}}><div style={{fontSize:190}}>{Math.round(scene.value*interpolate(f,[0,18],[0,1],clamp))}{scene.suffix}</div><div style={{height:12,width:`${interpolate(f,[0,18],[0,100],clamp)}%`,background:'#101710',borderRadius:8}}/></div>:
 <span style={{fontSize:Math.min(170,Math.max(84,1000/Math.max(5,scene.title.length))),color:brand.accent,background:'#080D0BEB',padding:'14px 26px',boxDecorationBreak:'clone',WebkitBoxDecorationBreak:'clone',textShadow:'0 2px 0 #000'}}>{scene.title}</span>}
 </div>;
}
function Captions({pages,accent}){
 const frame=useCurrentFrame(),{fps}=useVideoConfig(),ms=frame/fps*1000;const group=pages.find(g=>ms>=g[0].startMs&&ms<g.at(-1).endMs);
 if(!group)return null;
 return <div style={{position:'absolute',left:90,right:180,bottom:380,textAlign:'center',fontFamily:'VisionMontserrat',fontWeight:800,fontSize:64,lineHeight:1.18,color:'#fff',textShadow:'0 4px 4px #000,0 0 14px #000',background:'#080D0BD9',borderRadius:18,padding:'20px 24px',overflowWrap:'anywhere'}}>
 {group.map((w,i)=><span key={i} style={{color:ms>=w.startMs&&ms<w.endMs?accent:'#fff',display:'inline'}}>{i?' ':''}{w.text.toLowerCase()}</span>)}
 </div>;
}
function EndCard({brand}){
 const f=useCurrentFrame();const alpha=interpolate(f,[0,8],[0,1],clamp);
 return <AbsoluteFill style={{background:'#0B100EEB',opacity:alpha,justifyContent:'center',padding:'90px 180px 360px 90px',color:'white'}}>
 {brand.logo&&<Img src={brand.logo} style={{width:160,height:160,objectFit:'contain',marginBottom:40}}/>}
 <div style={{fontFamily:'VisionAnton',fontSize:110,lineHeight:1,color:brand.accent,overflowWrap:'anywhere'}}>{brand.name.toUpperCase()}</div>
 {brand.cta&&<div style={{fontFamily:'VisionMontserrat',fontWeight:800,fontSize:60,lineHeight:1.2,marginTop:42}}>{brand.cta}</div>}
 {brand.signature&&<div style={{fontFamily:'VisionMontserrat',fontWeight:600,fontSize:34,marginTop:24}}>{brand.signature}</div>}
 </AbsoluteFill>;
}
export function VisionPro({source='input.mp4',scenes=[],pages=[],duration=1,brand={accent:'#D7FF62',name:'VISION'},grade='none',burnCaptions=true}){
 const {fps}=useVideoConfig();
 return <AbsoluteFill style={{background:'#0B100E'}}>
 <Footage source={source} scenes={scenes} grade={grade}/>
 <AbsoluteFill style={{background:'linear-gradient(180deg,#0008 0%,transparent 35%,transparent 55%,#0009 100%)',pointerEvents:'none'}}/>
 {scenes.map(scene=><Sequence key={scene.id} name={scene.kind+': '+scene.title} from={Math.round(scene.start*fps)} durationInFrames={Math.max(1,Math.round(scene.end*fps)-Math.round(scene.start*fps))} layout="none"><Graphic scene={scene} brand={brand}/></Sequence>)}
 {burnCaptions&&<Captions pages={pages} accent={brand.accent}/>}
 {(brand.cta||brand.signature)&&duration>2&&<Sequence name="Assinatura e chamada" from={Math.max(0,Math.round((duration-1.3)*fps))}><EndCard brand={brand}/></Sequence>}
 </AbsoluteFill>;
}
