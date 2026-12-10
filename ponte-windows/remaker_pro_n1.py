"""REMAKER N1 beta: reference-guided local FFmpeg composition."""
import argparse, json, math, subprocess, tempfile, os, re, shutil
from pathlib import Path
import cv2
import numpy as np

def probe(p):
 r=subprocess.run(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(p)],capture_output=True,text=True,check=True)
 return json.loads(r.stdout)

def reference_style(path):
 from estilo_referencia_n1 import analyze_reference
 return analyze_reference(path)


def stamp(t):
 n=max(0,round(t*100)); h,n=divmod(n,360000); m,n=divmod(n,6000); s,c=divmod(n,100)
 return f"{h}:{m:02}:{s:02}.{c:02}"

def safe(s): return str(s).replace("\\"," ").replace("{","(").replace("}",")").replace("\n"," ")

def ass_color(rgb): return rgb[4:6]+rgb[2:4]+rgb[:2]

def event(layer,start,end,text):
 return f"Dialogue: {layer},{stamp(start)},{stamp(end)},Default,,0,0,0,,{text}"

def rectangle(x,y,w,h,color):
 return r"{\an7\pos("+str(x)+","+str(y)+r")\bord0\shad0\c&H"+color+r"&\p1}m 0 0 l "+str(w)+" 0 "+str(w)+" "+str(h)+" 0 "+str(h)

def edit(video,reference,transcript,output,instructions='',style=None):
 from instrucoes_n1 import validate
 opts=validate(instructions)
 src,ref,tr,out=[Path(v).resolve() for v in (video,reference,transcript,output)]
 if out.exists() or src==out or ref==out: raise ValueError("Saida ja existe")
 d=probe(src); duration=float(d["format"]["duration"])
 has_audio=any(s["codec_type"]=="audio" for s in d["streams"])
 print("Analisando referencia...",flush=True)
 if style is None:
  from estilo_referencia_n1 import analyze_references
  style=analyze_references([ref])
 accent=style.get('destaque','F28C28')
 if 'laranja' in instructions.lower():accent='F28C28'
 print(json.dumps({'ritmo':style['ritmo'],'destaque':accent,'layout':style.get('layout','inteiro')}),flush=True)
 segments=json.loads(tr.read_text(encoding="utf-8-sig"))
 words=[w for s in segments for w in s.get("palavras",[]) if w.get("inicio") is not None and w.get("fim") is not None and str(w.get("texto","")).strip()]

 # Segment-based panels; source audio is not cut or rewritten.
 panels=[]
 step=max(.35,float(style["ritmo"]))
 ref_duration=max(.001,float(style.get("duracao_referencia",duration)))
 scenes=[]
 for scene in style.get("cenas_candidatas",[]):
  s=max(0,min(duration,float(scene["inicio"])*duration/ref_duration))
  e=max(s,min(duration,float(scene["fim"])*duration/ref_duration))
  if e-s>=.1: scenes.append({**scene,"inicio":s,"fim":e})
 pulses=[]
 for scene in scenes[1:]:
  s=scene["inicio"]; e=min(scene["fim"],s+.65)
  if e-s>=.1:
   strength=min(.12,max(.025,float(scene.get("movimento",0))/350))
   pulses.append((s,e,strength))
 pulses=pulses[:60]
 t=step
 while style.get("layout")=="painel" and t<duration-3:
  end=min(t+step,duration-1)
  if end-t>1.5: panels.append((t,end))
  t+=2*step
 enable="+".join(f"between(t,{s:.3f},{e:.3f})" for s,e in panels) or "0"
 bg=style["fundo"]
 events=[]
 for s,e in panels:
  matching=[w["texto"].strip() for w in words if s<=float(w["inicio"])<e]
  phrase=" ".join(matching[:9]).strip()
  if not phrase: continue
  lines=[]; line=""
  for word in phrase.split():
   if len(line+" "+word)>24 and line: lines.append(line);line=word
   else: line=(line+" "+word).strip()
  if line: lines.append(line)
  events.append(event(0,s,e,rectangle(0,0,1080,615,ass_color(bg))))
  events.append(event(1,s,e,rectangle(70,105,940,405,"FFFFFF")))
  events.append(event(2,s,e,r"{\an7\pos(105,150)\fs36\bord0\shad0\c&H333333&}PONTO-CHAVE"))
  events.append(event(2,s,e,r"{\an7\pos(105,220)\fs57\bord0\shad0\c&H171717&\fad(140,120)}"+r"\N".join(safe(x) for x in lines[:3])))
  events.append(event(2,s,e,rectangle(105,450,210,12,ass_color(accent))))
 group_size=5 if "frases" in opts else 3
 for i in range(0,len(words),group_size):
  g=words[i:i+group_size];s=max(0,float(g[0]["inicio"]));e=min(duration,float(g[-1]["fim"]))
  if e<=s: continue
  text=" ".join(safe(w["texto"]).strip() for w in g)
  size=min(90,max(44,int(1500/max(1,len(text)))))
  motion=r"\fscx95\fscy95\t(0,110,\fscx100\fscy100)" if 'motion' in opts else ''
  events.append(event(3,s,e,r"{\an2\pos(540,1660)\fs"+str(size)+motion+r"\c&H"+ass_color(accent)+"&}"+text))
 header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,70,&H00FFFFFF,&H00FFFFFF,&H00171717,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,75,75,120,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory() as tmp:
  Path(tmp,"n1.ass").write_text(header+"\n".join(events),encoding="utf-8")
  # Fit the complete original frame; no automatic face crop.
  cap=cv2.VideoCapture(str(src)); raw_l=[]; raw_c=[]; raw_s=[]
  try:
   for t in np.linspace(0,max(0,duration-.2),min(24,max(1,int(duration)))):
    cap.set(cv2.CAP_PROP_POS_MSEC,float(t)*1000); ok,frame=cap.read()
    if not ok:continue
    sample=cv2.resize(frame,(96,96)); gray=cv2.cvtColor(sample,cv2.COLOR_BGR2GRAY)
    raw_l.append(float(gray.mean()));raw_c.append(float(gray.std()))
    raw_s.append(float(cv2.cvtColor(sample,cv2.COLOR_BGR2HSV)[:,:,1].mean()))
  finally:cap.release()
  brightness=0.; contrast=style.get('contraste',1); saturation=style.get('saturacao',1)
  if raw_l and 'luminancia_media' in style:
   brightness=float(np.clip((style['luminancia_media']-np.mean(raw_l))/255,-.12,.12))
   contrast=float(np.clip(style['contraste_medido']/max(15,np.mean(raw_c)),.85,1.25))
   saturation=float(np.clip(style['saturacao_medida']/max(20,np.mean(raw_s)),.7,1.35))
  filters=[f"eq=contrast={contrast:.3f}:saturation={saturation:.3f}:brightness={brightness:.3f}"]
  red,green,blue=[int(accent[i:i+2],16)/255 for i in (0,2,4)]
  filters.append(f"colorbalance=rm={(red-blue)*.025:.4f}:gm={(green-(red+blue)/2)*.015:.4f}:bm={(blue-red)*.025:.4f}")
  if opts & {'zoom','cinema'}:
   amplitude=max(0,min(.05,style.get('zoom_max',1.02)-1))
   zoom=f"1+{amplitude:.5f}*(0.5-0.5*cos(2*PI*on/{30*step:.3f}))"
   if pulses:
    zoom="1+"+"+".join(f"if(between(on,{s*30:.2f},{e*30:.2f}),{a:.4f}*(1-(on-{s*30:.2f})/{(e-s)*30:.2f}),0)" for s,e,a in pulses)
   filters.append(f"zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30")
  if 'transicoes' in opts:
   filters.extend(['fade=t=in:st=0:d=0.18',f'fade=t=out:st={max(0,duration-.18):.3f}:d=0.18'])
  filters.append('ass=n1.ass')
  graph=f"[0:v]fps=30,split=2[a][b];[a]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=0x{bg},setsar=1[full];[b]scale=1080:1304:force_original_aspect_ratio=decrease,pad=1080:1304:(ow-iw)/2:(oh-ih)/2:color=0x{bg},setsar=1[small];[full][small]overlay=0:616:enable='{enable}'[v];[v]"+','.join(filters)+'[vout]'
  target=out.with_name(out.stem+".partial.mp4")
  if target.exists(): raise ValueError("Saida parcial anterior existe")
  print("Renderizando composicao local...",flush=True)
  subprocess.run(["ffmpeg","-nostdin","-n","-hide_banner","-stats_period","3","-i",str(src),"-filter_complex_threads","2","-filter_complex",graph,"-map","[vout]","-map","0:a:0?","-c:v","libx264","-threads","2","-preset","fast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",*(["-af","loudnorm=I=-16:TP=-1.5:LRA=11"] if has_audio and 'audio' in opts else []),"-movflags","+faststart",str(target)],cwd=tmp,check=True)
  v=probe(target); actual=float(v["format"]["duration"])
  stream=next(s for s in v["streams"] if s["codec_type"]=="video")
  if abs(actual-duration)>.5 or (stream["width"],stream["height"])!=(1080,1920): raise ValueError("Validacao de duracao/resolucao falhou")
  subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(target),"-f","null","-"],check=True)
  os.replace(target,out)
 report={"cenas_adaptadas":scenes,"pulsos_zoom":pulses if opts & {"zoom","cinema"} else [],"ajustes_cor":{"brilho":brightness,"contraste":contrast,"saturacao":saturation},"referencia":style,"paineis":panels,"duracao":actual,"motor":"FFmpeg + ASS","instrucoes_aplicadas":sorted(opts),"legendas":bool(words),"limitacoes":style.get("limites",["analise visual heuristica"])}
 out.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 print("CONCLUIDO:",out,flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('video',type=Path);p.add_argument('reference',type=Path);p.add_argument('transcript',type=Path);p.add_argument('output',type=Path)
 a=p.parse_args();edit(a.video,a.reference,a.transcript,a.output)

if __name__=='__main__':main()
