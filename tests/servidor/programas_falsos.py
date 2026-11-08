"""Programas de mentira para os testes do instalador e da tela Programas.

Cada programa é um script numa pasta que faz o papel do PATH. O winget de mentira "instala" escrevendo o
programa nessa mesma pasta, como o de verdade faria, e anota cada chamada em winget.log.
"""
import json
import os
import stat
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(os.name == "nt", reason="scripts de mentira em sh")

# o que cada programa de verdade escreve com --version (versões do pcprincipal em 11/2026)
SAIDAS = {
    "python3.12": "Python 3.12.7",
    "ffmpeg": "ffmpeg version 7.1-full_build-www.gyan.dev Copyright (c) 2000-2024 the FFmpeg developers",
    "node": "v22.11.0",
    "npx": "10.9.0",
    "git": "git version 2.47.0.windows.2",
    "yt-dlp": "2025.10.22",
    "deno": "deno 2.5.6 (stable, release, x86_64-pc-windows-msvc)",
    "claude": "2.0.37 (Claude Code)",
}

# o pacote do winget de cada programa e o executável que ele deixa no PATH
PACOTES = {
    "Python.Python.3.12": "python3.12",
    "Gyan.FFmpeg": "ffmpeg",
    "OpenJS.NodeJS.LTS": "node",
    "Git.Git": "git",
    "yt-dlp.yt-dlp": "yt-dlp",
    "DenoLand.Deno": "deno",
}


def _executavel(arquivo: Path, conteudo: str) -> None:
    arquivo.write_text(conteudo, encoding="utf-8")
    arquivo.chmod(arquivo.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def programa(pasta: Path, nome: str) -> None:
    """Põe no PATH de mentira um programa que só responde a versão. O git de mentira faz o resto com o git de verdade."""
    if nome == "git":
        _executavel(pasta / "git", f'#!/bin/sh\nif [ "$1" = "--version" ]; then echo "{SAIDAS["git"]}"; else exec /usr/bin/git "$@"; fi\n')
        return
    _executavel(pasta / nome, f"#!/bin/sh\necho '{SAIDAS[nome]}'\n")


def caminho(tmp_path: Path, *nomes: str) -> Path:
    pasta = tmp_path / "bin"
    pasta.mkdir(exist_ok=True)
    for n in nomes:
        programa(pasta, n)
    return pasta


def winget(pasta: Path, falha: str | None = None, sem_claude_code: bool = True, espera: float = 0) -> Path:
    """winget de mentira. `falha`: o pacote que dá erro ao instalar. Sem pacote do Claude Code, como hoje."""
    (pasta / "winget.json").write_text(json.dumps({
        "pacotes": PACOTES, "saidas": SAIDAS, "falha": falha, "sem_claude_code": sem_claude_code, "espera": espera}), encoding="utf-8")
    _executavel(pasta / "winget", '''#!/usr/bin/env python3
import json, os, sys, time
pasta = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(pasta, "winget.json"), encoding="utf-8"))
open(os.path.join(pasta, "winget.log"), "a", encoding="utf-8").write(" ".join(sys.argv[1:]) + "\\n")
args = sys.argv[1:]
pacote = args[args.index("--id") + 1] if "--id" in args else None
if args[0] == "show":
    sys.exit(1 if (pacote == "Anthropic.ClaudeCode" and cfg["sem_claude_code"]) else 0)
if args[0] == "install":
    print("Encontrado " + pacote, flush=True)
    time.sleep(cfg["espera"])
    if pacote == cfg["falha"] or pacote not in cfg["pacotes"]:
        print("O instalador falhou com o código de saída: 1603", flush=True)
        sys.exit(1)
    exe = cfg["pacotes"][pacote]
    caminho = os.path.join(pasta, exe)
    open(caminho, "w").write("#!/bin/sh\\necho '" + cfg["saidas"][exe] + "'\\n")
    os.chmod(caminho, 0o755)
    print("Instalado com êxito", flush=True)
''')
    return pasta


def powershell(pasta: Path) -> None:
    """powershell de mentira: o instalador oficial do Claude Code deixa o claude no PATH."""
    _executavel(pasta / "powershell", f'''#!/usr/bin/env python3
import os, sys
pasta = os.path.dirname(os.path.abspath(__file__))
open(os.path.join(pasta, "powershell.log"), "a", encoding="utf-8").write(" ".join(sys.argv[1:]) + "\\n")
if "irm https://claude.ai/install.ps1 | iex" in sys.argv:
    caminho = os.path.join(pasta, "claude")
    open(caminho, "w").write("#!/bin/sh\\necho '{SAIDAS["claude"]}'\\n")
    os.chmod(caminho, 0o755)
    print("Claude Code instalado", flush=True)
''')


def chamadas(pasta: Path, programa_: str = "winget") -> list[str]:
    log = pasta / f"{programa_}.log"
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def ambiente(tmp_path: Path, pasta: Path) -> dict:
    """Só o PATH de mentira, sem as pastas do Windows: o que não estiver ali não existe."""
    return {"PATH": str(pasta), "APPDATA": str(tmp_path / "AppData" / "Roaming")}
