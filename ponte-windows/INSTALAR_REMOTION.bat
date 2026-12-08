@echo off
setlocal
chcp 65001 >nul
title Remake Vision - Instalacao Remotion
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
 echo Instale Node.js LTS em https://nodejs.org/ e execute este arquivo novamente.
 start "" "https://nodejs.org/"
 pause
 exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
 echo npm nao encontrado. Reinstale Node.js LTS.
 pause
 exit /b 1
)
cd /d "%~dp0remotion"
if not exist package.json (
 echo Baixe e extraia o pacote completo do Remake Vision antes de instalar.
 pause
 exit /b 1
)
node -e "const p=require('./package.json'); for(const [name,version] of Object.entries({...p.dependencies,...p.devDependencies})){if(require(name+'/package.json').version!==version)process.exit(1)};require('@remotion/renderer')" >nul 2>nul
if not errorlevel 1 goto validar
call npm ci --no-audit --no-fund
if errorlevel 1 (
 echo Falha na instalacao do Remotion.
 pause
 exit /b 1
)
:validar
node --input-type=module -e "import('@remotion/renderer').then(()=>console.log('Remotion carregado; dependencias existentes preservadas')).catch(e=>{console.error(e);process.exit(1)})"
if errorlevel 1 (
 echo Falha ao carregar o renderizador.
 pause
 exit /b 1
)
echo Dependencias Node instaladas. Ainda e necessario testar a renderizacao.
echo Feche a Ponte antiga e inicie INICIAR_PONTE_N1.bat na pasta atualizada.
pause
