@echo off
chcp 65001 >nul
title Tavares Editor - instalador
rem Confere os programas, pergunta antes de instalar cada um, instala as skills e prepara o painel.
rem Rodar de novo so mostra o que falta. Nada e posto para abrir com o Windows.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalador\instalar.ps1"
echo.
pause
