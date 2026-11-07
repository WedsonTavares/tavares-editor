@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if exist "%PY%" (
  "%PY%" "..\motor\mapa_shorts.py" "%~dp0." %*
) else (
  py -3 "..\motor\mapa_shorts.py" "%~dp0." %*
)
echo.
pause
