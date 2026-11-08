@echo off
chcp 65001 >nul
rem Abre o painel Tavares Editor. O console do servidor fica minimizado na barra de tarefas.
rem Para desligar, feche a janela do painel (ou use "Fechar painel").
if not "%~1"=="--minimizado" (
  start "Tavares Editor (servidor)" /min cmd /c ""%~f0" --minimizado"
  exit /b
)
title Tavares Editor (servidor)
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo O painel ainda nao foi instalado. De dois cliques no INSTALAR.bat desta pasta.
  pause
  exit /b 1
)
if not exist "tela\dist\index.html" (
  echo A tela ainda nao foi compilada. De dois cliques no INSTALAR.bat desta pasta.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m servidor
if errorlevel 1 pause
