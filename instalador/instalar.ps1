# Tavares Editor: instalador do Windows.
# O INSTALAR.bat chama este script. Ele garante o Python 3.12 (com a sua permissão) e passa o resto para o
# instalador em Python (servidor\instalador.py): os outros programas, as skills do Claude e o próprio painel.
# Nada é posto para abrir com o Windows.

# 'Continue' de propósito: no PowerShell 5.1, 'Stop' transforma em erro qualquer aviso que um programa escreva.
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$raiz = Split-Path -Parent $PSScriptRoot

function Achar-Python {
    $candidatos = @()
    if ($env:LOCALAPPDATA) { $candidatos += Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe' }
    if ($env:ProgramFiles) { $candidatos += Join-Path $env:ProgramFiles 'Python312\python.exe' }
    foreach ($c in $candidatos) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $caminho = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $caminho) { return "$caminho".Trim() }
    }
    return $null
}

function Perguntar-Sim([string]$pergunta) {
    while ($true) {
        $r = "$(Read-Host "$pergunta (S/N)")".Trim().ToLower()
        if ($r -eq 's' -or $r -eq 'sim') { return $true }
        if ($r -eq 'n' -or $r -eq 'nao' -or $r -eq 'não') { return $false }
        Write-Host '  Responda S para sim ou N para não.'
    }
}

Write-Host 'Tavares Editor: instalador' -ForegroundColor Cyan
$python = Achar-Python
if (-not $python) {
    Write-Host ''
    Write-Host 'O painel roda no Python 3.12, que não está neste PC.'
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host 'Este PC está sem o winget. Instale o Instalador de Aplicativo da Microsoft e rode o INSTALAR.bat de novo:'
        Write-Host '  https://apps.microsoft.com/detail/9NBLGGH4NNS1'
        exit 1
    }
    if (-not (Perguntar-Sim 'Instalar o Python 3.12 pelo winget, aceitando a licença do programa?')) {
        Write-Host 'Sem o Python o painel não roda. Rode o INSTALAR.bat de novo quando quiser.'
        exit 1
    }
    Write-Host 'Instalando o Python 3.12. O Windows pode pedir permissão de administrador.'
    winget install --id Python.Python.3.12 --exact --source winget --accept-package-agreements --accept-source-agreements --disable-interactivity
    $python = Achar-Python
    if (-not $python) {
        Write-Host 'O Python não ficou instalado. Veja a mensagem acima e rode o INSTALAR.bat de novo.'
        exit 1
    }
}

Set-Location -LiteralPath $raiz
& $python -X utf8 -m servidor.instalador
exit $LASTEXITCODE
