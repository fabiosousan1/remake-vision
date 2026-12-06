@echo off
title INSTALAR PONTE ESTILO N1
echo Instalando dependencias do baixador...
python -c "import sys" >nul 2>nul
if not errorlevel 1 (
 python -m pip install gallery-dl yt-dlp
) else (
 py -3 -m pip install gallery-dl yt-dlp
)
if errorlevel 1 (
 echo Falha na instalacao. Verifique Python e internet.
 pause
 exit /b 1
)
echo.
echo Instalacao concluida. Execute INICIAR_PONTE_N1.bat
pause
