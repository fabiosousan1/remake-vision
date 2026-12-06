"""Experimental Remotion render adapter. Run only after installing licensed dependencies."""
from pathlib import Path
import json, subprocess, tempfile, shutil, argparse
from editor_n1 import duration, transcribe
from midia_n1 import validate_output

def edit(source, target, subtitle=True):
    source, target = validate_output(source, target)
    root = Path(__file__).resolve().parent / "remotion"
    if not shutil.which("node") or not (root / "node_modules").is_dir():
        raise RuntimeError("Instale Node.js e execute npm install na pasta remotion.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rv_") as tmp:
        tmp = Path(tmp)
        base = tmp / "base.mp4"
        subprocess.run(["ffmpeg","-nostdin","-y","-v","error","-i",str(source),
            "-vf","scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1",
            "-r","30","-c:v","libx264","-preset","veryfast","-c:a","aac",str(base)],check=True)
        words = transcribe(base,"tiny") if subtitle else []
        plan = {"duration":duration(base),"words":[{"start":a,"end":b,"text":w} for a,b,w in words if w and b>a]}
        # Primeira etapa: movimentos e títulos guiados pelas frases, sem depender de assets externos.
        scenes = []
        group = []
        for word in plan["words"]:
            if group and (word["start"]-group[-1]["end"] > .5 or word["end"]-group[0]["start"] > 3.5 or len(group)>=9):
                scenes.append(group)
                group = []
            group.append(word)
        if group:
            scenes.append(group)
        plan["style"] = "premium"
        plan["scenes"] = [
            {"start": g[0]["start"], "end": min(plan["duration"], g[-1]["end"]+.1),
             "zoom": 1.09 if i%3==0 else 1.04 if i%3==1 else 1.0,
             **({"title": " ".join(w["text"] for w in g[:3])} if i%4==0 and len(g)>=3 else {})}
            for i,g in enumerate(scenes)
        ]
        manifest = tmp / "plan.json"
        manifest.write_text(json.dumps(plan,ensure_ascii=False),encoding="utf-8")
        result = tmp / "render.mp4"
        subprocess.run(["node",str(root/"render.mjs"),str(base),str(manifest),str(result)],cwd=root,check=True,timeout=3600)
        if not result.is_file() or result.stat().st_size==0:
            raise RuntimeError("Render não gerado.")
        duration(result)
        shutil.copy2(result,target)
    return {"output":str(target),"clips":1,"captions":bool(words)}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("video");p.add_argument("saida")
    a=p.parse_args()
    print(json.dumps(edit(a.video,a.saida),ensure_ascii=False))
