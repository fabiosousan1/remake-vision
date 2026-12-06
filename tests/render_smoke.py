"""Renderiza mídia sintética; não baixa modelos nem lê vídeos pessoais."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ponte-windows'))
import editor_n1_v14 as renderer

with tempfile.TemporaryDirectory(prefix='n1_smoke_') as directory:
    source, target = Path(directory) / 'source.mp4', Path(directory) / 'result.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=gray:s=320x240:r=30:d=1',
                    '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1', '-c:v', 'libx264', '-c:a', 'aac',
                    '-shortest', str(source)], check=True)
    scene = {'inicio': 0.1, 'fim': 0.9, 'fala': 'Resultado N1',
             'palavras': [{'inicio': 0.1, 'fim': 0.45, 'texto': 'Resultado'}, {'inicio': 0.45, 'fim': 0.9, 'texto': 'N1'}]}
    with patch.object(sys, 'argv', ['editor_n1_v14.py', str(source), str(target), '--instructions', 'premium']), \
         patch.object(renderer, 'plan', return_value={'cenas': [scene]}), contextlib.redirect_stdout(io.StringIO()):
        renderer.main()
    data = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(target)]))
    video = next(stream for stream in data['streams'] if stream['codec_type'] == 'video')
    assert (video['width'], video['height']) == (1080, 1920)
    assert video['pix_fmt'] == 'yuv420p'
    assert any(stream['codec_type'] == 'audio' for stream in data['streams'])
    assert 0.9 <= float(data['format']['duration']) <= 1.3
    report = json.loads(target.with_suffix('.direcao.json').read_text(encoding='utf-8'))
    assert {'cinema', 'zoom', 'motion', 'frases'} <= set(report['instrucoes_aplicadas'])
    subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', str(target), '-f', 'null', '-'], check=True)
    print('SMOKE OK: MP4 1080x1920, yuv420p, audio, duracao e relatorio premium validados. Transcricao simulada.')
