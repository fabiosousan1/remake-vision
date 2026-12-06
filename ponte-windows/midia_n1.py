"""Leitura de mídia e transcrição compartilhadas pelos motores locais."""
import json
import os
import math
from pathlib import Path
import subprocess


def probe(video):
    result = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(video)],
                            capture_output=True, encoding='utf-8', errors='replace')
    if result.returncode:
        raise ValueError('O arquivo não é um vídeo válido ou está corrompido.')
    data = json.loads(result.stdout)
    if not any(stream['codec_type'] == 'video' for stream in data['streams']):
        raise ValueError('O arquivo não contém vídeo legível.')
    duration=float(data.get('format',{}).get('duration',0))
    if not math.isfinite(duration) or duration<=0:
        raise ValueError('O vídeo não tem duração válida.')
    return data


def transcribe(video, model_name='small'):
    data = probe(video)
    if not any(stream['codec_type'] == 'audio' for stream in data['streams']):
        return []
    from faster_whisper import WhisperModel
    import numpy as np
    # FFmpeg decodifica o áudio; evita incompatibilidades entre PyAV e o arquivo.
    raw = subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(video), '-vn',
                                   '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'])
    audio = np.frombuffer(raw, dtype=np.float32).copy()
    if not audio.size:
        return []
    model = WhisperModel(os.environ.get('N1_WHISPER_MODEL', model_name), device='cpu', compute_type='int8',
                         local_files_only=os.environ.get('HF_HUB_OFFLINE') == '1')
    segments, _ = model.transcribe(audio, language='pt', beam_size=1, word_timestamps=True, vad_filter=True)
    return [(float(word.start), float(word.end), word.word.strip())
            for segment in segments for word in segment.words or [] if word.end > word.start and word.word.strip()]


def validate_output(source, target):
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target or target.exists():
        raise ValueError('Escolha uma saída nova, diferente do vídeo original.')
    if not source.is_file():
        raise FileNotFoundError(source)
    probe(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    return source, target
