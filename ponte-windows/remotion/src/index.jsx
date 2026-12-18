import {VisionPro} from './VisionPro';
import React from 'react';
import {ProfessionalReference} from './ProfessionalReference';
import {AbsoluteFill,Composition,OffthreadVideo,Img,registerRoot,staticFile,useCurrentFrame,useVideoConfig,interpolate,spring} from 'remotion';
const themes={educativo:{accent:'#d9fa72',ink:'#111111',font:'Impact, Arial Black, sans-serif'},premium:{accent:'#68e4d1',ink:'#101c24',font:'Arial, sans-serif'},cinema:{accent:'#f4e6d0',ink:'#161616',font:'Georgia, serif'}};
const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp'};
function phrases(words){
 const out=[];let group=[];
 for(const w of words){if(!w||!w.text||!Number.isFinite(w.start)||!Number.isFinite(w.end))continue;
 if(group.length&&(group.length>=6||w.start-group[group.length-1].end>.42||w.end-group[0].start>2.8||/[.!?]$/.test(group[group.length-1].text.trim()))){out.push(group);group=[]}
 group.push(w)}if(group.length)out.push(group);return out;
}
function Video({words=[],duration=1,source='input.mp4',style='premium',scenes=[],captionSize=64,showCaptions=true}){
 const frame=useCurrentFrame(),{fps}=useVideoConfig(),t=frame/fps,theme=themes[style]||themes.premium;
 const groups=React.useMemo(()=>phrases(words),[words]);
 const group=groups.find(g=>t>=g[0].start&&t<g[g.length-1].end+.12)||[];
 const scene=scenes.find(s=>t>=s.start&&t<s.end);
 const local=scene?Math.max(0,frame-Math.round(scene.start*fps)):0;
 const enter=scene?spring({frame:local,fps,config:{damping:19,stiffness:130,mass:.8}}):1;
 const hasAsset=Boolean(scene&&scene.asset&&/^[a-zA-Z0-9_.-]+$/.test(scene.asset));
 const split=hasAsset&&scene.layout==='split',full=hasAsset&&scene.layout==='full';
 const zoom=scene?.zoom?interpolate(local,[0,Math.max(1,(scene.end-scene.start)*fps)],[1,Math.min(1.12,Math.max(1,scene.zoom))],clamp):1;
 const captionText=group.map(w=>w.text.trim()).join(' ');
 const emphasis=group.reduce((best,w)=>w.text.trim().length>(best?.text.trim().length||0)?w:best,null);
 return <AbsoluteFill style={{backgroundColor:'#101217',overflow:'hidden'}}>
 <div style={{position:'absolute',inset:0,top:split?'48%':0,overflow:'hidden'}}>
 <OffthreadVideo src={staticFile(source)} style={{width:'100%',height:'100%',objectFit:split?'contain':'cover',transform:'scale('+zoom+')',filter:style==='cinema'?'contrast(1.04) saturate(.92)':'none'}}/>
 </div>
 {hasAsset&&<div style={{position:'absolute',left:split?48:0,right:split?48:0,top:split?160:0,bottom:split?'54%':0,borderRadius:split?28:0,overflow:'hidden',border:split?'2px solid '+theme.accent:'none',opacity:full||split?1:.92,transform:'translateY('+((1-enter)*30)+'px)'}}><Img src={staticFile(scene.asset)} style={{width:'100%',height:'100%',objectFit:full?'cover':'contain'}}/></div>}
 {scene?.title&&<div style={{position:'absolute',top:180,left:70,right:70,textAlign:'center',transform:'translateY('+((1-enter)*45)+'px)',opacity:Math.min(1,enter),fontFamily:theme.font,fontSize:scene.title.length>30?68:96,fontWeight:800,lineHeight:1.05,color:style==='educativo'?theme.ink:theme.accent,textShadow:style==='educativo'?'none':'0 3px 14px #0009'}}><span style={{background:style==='educativo'?theme.accent:'transparent',padding:'8px 18px',boxDecorationBreak:'clone',WebkitBoxDecorationBreak:'clone',borderRadius:8}}>{scene.title}</span></div>}
 {showCaptions&&group.length>0&&<div style={{position:'absolute',left:90,right:90,bottom:split?245:340,textAlign:'center',fontFamily:theme.font,fontWeight:style==='cinema'?600:800,fontSize:captionText.length>35?captionSize*.83:captionSize,lineHeight:1.18,color:'#fff',textShadow:'0 3px 10px #000, 0 0 5px #000',overflowWrap:'anywhere'}}>
 {group.map((w,i)=><span key={i} style={{display:'inline',color:w===emphasis?theme.accent:'#fff'}}>{i?' ':''}{w.text.trim()}</span>)}
 </div>}
 </AbsoluteFill>;
}
function Root(){return <>
 <Composition id="VISIONPro" component={VisionPro} width={1080} height={1920} fps={30} durationInFrames={120} defaultProps={{duration:4,words:[],pages:[],scenes:[],brand:{name:"VISION",accent:"#D7FF62"}}} calculateMetadata={({props})=>({durationInFrames:Math.max(1,Math.ceil(props.duration*30))})}/>
 <Composition id="RemakeVision" component={Video} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{words:[],duration:1,source:'input.mp4',style:'premium',scenes:[],captionSize:64,showCaptions:true}} calculateMetadata={({props})=>({durationInFrames:Math.max(1,Math.ceil(props.duration*30))})}/>
 <Composition id="N1Professional" component={ProfessionalReference} width={1080} height={1920} fps={30} durationInFrames={360} defaultProps={{source:'input.mp4',captions:[],duration:12,template:{accent:'#D4E900',cycleSeconds:26.4,title:'Sua edição',brand:'REMAKE VISION'}}} calculateMetadata={({props})=>({durationInFrames:Math.max(1,Math.ceil(props.duration*30))})}/>
 </>;}
registerRoot(Root);
