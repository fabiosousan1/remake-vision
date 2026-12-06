@echo off
chcp 65001 >nul
title ESTILO CLOUD N1 - CONEXAO WINDOWS
cd /d "%~dp0"
setlocal
python -c "import sys; assert sys.version_info >= (3, 10); import faster_whisper" >nul 2>nul
if not errorlevel 1 (
 python iniciar_n1.py
 goto fim
)
py -3 -c "import sys; assert sys.version_info >= (3, 10); import faster_whisper" >nul 2>nul
if not errorlevel 1 (
 py -3 iniciar_n1.py
 goto fim
)
echo Nenhum Python funcional com faster-whisper foi encontrado.
echo As dependencias instaladas nao foram alteradas. Consulte README.md.
pause
exit /b 1
:fim
if errorlevel 1 echo Verifique se Python esta instalado e se a porta 8765 esta livre.
pause
