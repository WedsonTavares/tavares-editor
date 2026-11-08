@echo off
chcp 65001 >nul
title Tavares Editor - instalador
rem Confere os programas, pergunta antes de instalar cada um, instala as skills e prepara o painel.
rem Sozinho (baixado do GitHub, fora da pasta do painel), primeiro baixa o painel para a Area de Trabalho.
rem Rodar de novo so mostra o que falta. Nada e posto para abrir com o Windows.
if not exist "%~dp0instalador\instalar.ps1" goto baixar
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalador\instalar.ps1"
goto fim
:baixar
set "TAVARES_BAT=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$l = Get-Content -LiteralPath $env:TAVARES_BAT -Encoding UTF8; $i = [array]::IndexOf($l, '#BAIXAR'); Invoke-Expression ($l[($i + 1)..($l.Count - 1)] -join [Environment]::NewLine)"
:fim
echo.
pause
exit /b
#BAIXAR
# Daqui para baixo é PowerShell: o trecho acima lê estas linhas e roda quando o INSTALAR.bat está sozinho.
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$repositorio = 'https://github.com/WedsonTavares/tavares-editor.git'
$destino = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Tavares Editor'

function Perguntar-Sim([string]$pergunta) {
    while ($true) {
        $r = "$(Read-Host "$pergunta (S/N)")".Trim().ToLower()
        if ($r -eq 's' -or $r -eq 'sim') { return $true }
        if ($r -eq 'n' -or $r -eq 'nao' -or $r -eq 'não') { return $false }
        Write-Host '  Responda S para sim ou N para não.'
    }
}

function Achar-Git {
    $g = Get-Command git -ErrorAction SilentlyContinue
    if ($g) { return $g.Source }
    foreach ($c in @((Join-Path $env:ProgramFiles 'Git\cmd\git.exe'), (Join-Path $env:LOCALAPPDATA 'Programs\Git\cmd\git.exe'))) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    return $null
}

Write-Host 'Tavares Editor: instalador' -ForegroundColor Cyan
Write-Host "Este INSTALAR.bat está fora da pasta do painel. Primeiro ele baixa o painel do GitHub para $destino."
if (Test-Path -LiteralPath (Join-Path $destino 'instalador\instalar.ps1')) {
    Write-Host 'O painel já está nessa pasta. Seguindo com a instalação de lá.'
} else {
    if ((Test-Path -LiteralPath $destino) -and (Get-ChildItem -LiteralPath $destino -Force | Select-Object -First 1)) {
        Write-Host "Já existe a pasta $destino com outros arquivos. Mude o nome dela e rode o INSTALAR.bat de novo."
        exit 1
    }
    $git = Achar-Git
    if (-not $git) {
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
            Write-Host 'Este PC está sem o winget. Instale o Instalador de Aplicativo da Microsoft e rode o INSTALAR.bat de novo:'
            Write-Host '  https://apps.microsoft.com/detail/9NBLGGH4NNS1'
            exit 1
        }
        if (-not (Perguntar-Sim 'Para baixar o painel é preciso o Git. Instalar o Git (com o Git Bash) pelo winget, aceitando a licença do programa?')) {
            Write-Host 'Sem o Git não dá para baixar o painel. Rode o INSTALAR.bat de novo quando quiser.'
            exit 1
        }
        Write-Host 'Instalando o Git. O Windows pode pedir permissão de administrador.'
        winget install --id Git.Git --exact --source winget --accept-package-agreements --accept-source-agreements --disable-interactivity
        $git = Achar-Git
        if (-not $git) {
            Write-Host 'O Git não ficou instalado. Veja a mensagem acima e rode o INSTALAR.bat de novo.'
            exit 1
        }
    }
    if (-not (Perguntar-Sim "Baixar o painel do GitHub para $destino? O Git abre o navegador para você entrar no GitHub com a conta WedsonTavares.")) {
        exit 1
    }
    & $git clone $repositorio $destino
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'Não deu para baixar. Confira se esta página abre com a conta WedsonTavares e rode de novo:'
        Write-Host '  https://github.com/WedsonTavares/tavares-editor'
        exit 1
    }
}
& (Join-Path $destino 'instalador\instalar.ps1')
exit $LASTEXITCODE
