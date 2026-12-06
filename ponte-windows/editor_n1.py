"""Editor local gratuito do ESTILO CLOUD N1. Requer FFmpeg no PATH; legendas opcionais com faster-whisper."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import tempfile

def run(cmd, cwd=None):
    subprocess.run(cmd, check=True, cwd=cwd)

def duration(video):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
                       capture_output=True, text=True, check=True)
    return float(p.stdout.strip())

def segments(video, length):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-af",
                        "silencedetect=noise=-35dB:d=0.45", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    events = []
    for line in p.stderr.splitlines():
        start = re.search(r"silence_start: ([\d.]+)", line)
        end = re.search(r"silence_end: ([\d.]+)", line)
        if start:
            events.append(("start", float(start.group(1))))
        if end:
            events.append(("end", float(end.group(1))))
    spans = []
    cursor = 0.0
    for kind, t in events:
        if kind == "start":
            if t - cursor > 0.25:
                spans.append((cursor, min(length, t + 0.08)))
        else:
            cursor = max(0.0, t - 0.08)
    if length - cursor > 0.25:
        spans.append((cursor, length))
    return [(max(0, a), min(length, b)) for a, b in spans if b - a >= 0.25] or [(0, length)]

def transcribe(video, model_name):
    from midia_n1 import transcribe as shared_transcribe
    return shared_transcribe(video, model_name)


def srt_time(seconds):
    ms = int(max(0, seconds) * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"

def captions(words, spans, path):
    output = []
    offset = 0.0
    for a, b in spans:
        for start, end, word in words:
            if word and start < b and end > a:
                output.append((offset + max(0, start-a), offset + min(b-a, end-a), word))
        offset += b-a
    lines = []
    for i in range(0, len(output), 4):
        group = output[i:i+4]
        if not group:
            continue
        lines.append(f"{i//4+1}\n{srt_time(group[0][0])} --> {srt_time(group[-1][1])}\n" +
                     " ".join(x[2] for x in group) + "\n")
    path.write_text("\n".join(lines), encoding="utf-8")

def edit(source, target, subtitle=False, model="tiny"):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("Instale o FFmpeg e adicione ffmpeg/ffprobe ao PATH do Windows.")
    source, target = Path(source).resolve(), Path(target).resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if source == target or target.exists():
        raise ValueError("A saída deve ser diferente do vídeo original.")
    target.parent.mkdir(parents=True, exist_ok=True)
    length = duration(source)
    spans = segments(source, length)
    with tempfile.TemporaryDirectory(prefix="estilo_n1_") as temp:
        folder = Path(temp)
        clips = []
        for i, (a, b) in enumerate(spans):
            clip = folder / f"parte_{i:04}.mp4"
            run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-i", str(source),
                 "-t", str(b-a), "-vf",
                 "scale=1080:1920:force_original_aspect_ratio=decrease,"
                 "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1",
                 "-r", "30", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "22", "-c:a", "aac", "-ar", "44100", "-ac", "2",
                 str(clip)])
            clips.append(clip)
        listing = folder / "concat.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
        joined = folder / "unido.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i",
             str(listing), "-c", "copy", str(joined)])
        if subtitle:
            words = transcribe(source, model)
            subs = folder / "legendas.srt"
            captions(words, spans, subs)
            if subs.stat().st_size:
                # Use caminho relativo dentro da pasta temporária para evitar escapes no filtro.
                run(["ffmpeg", "-y", "-v", "error", "-i", str(joined), "-vf",
                     "subtitles=legendas.srt:force_style='FontName=Arial,FontSize=20,"
                     "PrimaryColour=&H0000FFFF,OutlineColour=&H00000000,"
                     "BorderStyle=1,Outline=2,Alignment=2,MarginV=110'",
                     "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                     "-c:a", "copy", str(target)], cwd=folder)
                return {"output": str(target), "clips": len(clips), "captions": True}
        shutil.copy2(joined, target)
    return {"output": str(target), "clips": len(clips), "captions": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Edição automática gratuita ESTILO CLOUD N1")
    parser.add_argument("video", help="Caminho do MP4 original")
    parser.add_argument("saida", help="Caminho do MP4 editado")
    parser.add_argument("--legendas", action="store_true", help="Legendas automáticas com faster-whisper")
    parser.add_argument("--modelo", default="tiny", help="Modelo Whisper: tiny, base, small")
    args = parser.parse_args()
    print(json.dumps(edit(args.video, args.saida, args.legendas, args.modelo), ensure_ascii=False))
