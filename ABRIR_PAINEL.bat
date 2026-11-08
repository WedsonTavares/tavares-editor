@echo off
chcp 65001 >nul
rem Abre o painel Tavares Editor. O console do servidor fica minimizado na barra de tarefas.
rem Para desligar, feche a janela do painel (ou use "Fechar painel").
rem Depois de um Atualizar, esta janela prepara so o que mudou (bibliotecas e tela) antes de abrir o painel.
cd /d "%~dp0"
if "%~1"=="--minimizado" goto servidor
if not exist ".venv\Scripts\python.exe" (
  echo O painel ainda nao foi instalado. De dois cliques no INSTALAR.bat desta pasta.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -m servidor.instalador --preparar
if errorlevel 1 (
  echo Nao deu para preparar a versao nova do painel. Veja a mensagem acima e de dois cliques no INSTALAR.bat.
  pause
  exit /b 1
)
if not exist "tela\dist\index.html" (
  echo A tela ainda nao foi compilada. De dois cliques no INSTALAR.bat desta pasta.
  pause
  exit /b 1
)
start "Tavares Editor (servidor)" /min cmd /c ""%~f0" --minimizado"
exit /b
:servidor
title Tavares Editor (servidor)
".venv\Scripts\python.exe" -m servidor
if errorlevel 1 pause
