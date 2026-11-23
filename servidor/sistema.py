"""O sistema operacional de verdade: Windows no PC de produção, Linux para desenvolver.

É o único lugar do painel que conhece o Windows. Nos testes, entra um falso no lugar.
"""
import os
import platform
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

WINDOWS = platform.system() == "Windows"

# A janela de pastas roda num Python à parte para não travar o servidor e para abrir na frente de tudo.
_ESCOLHER_PASTA = """
import sys, tkinter as tk
from tkinter import filedialog
raiz = tk.Tk(); raiz.withdraw(); raiz.attributes('-topmost', True)
escolha = filedialog.askdirectory(initialdir=sys.argv[1] or None, title='Escolha a pasta', mustexist=False)
print(escolha or '')
"""


def pasta_de_dados() -> Path:
    """Banco, logins e chaves do painel: fora do repositório e do estúdio."""
    if os.environ.get("TAVARES_DADOS"):
        return Path(os.environ["TAVARES_DADOS"])
    if WINDOWS:
        return Path(os.environ["LOCALAPPDATA"]) / "TavaresEditor"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "tavares-editor"


def _pasta_que_existe(p: Path | None) -> Path | None:
    while p is not None and not p.exists():
        p = p.parent if p.parent != p else None
    return p


class SistemaDoComputador:
    def area_de_trabalho(self) -> Path:
        if WINDOWS:
            import ctypes

            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0:  # CSIDL_DESKTOPDIRECTORY
                return Path(buf.value)
            return Path.home() / "Desktop"
        try:
            r = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0 and r.stdout.strip():
                return Path(r.stdout.strip())
        except OSError:
            pass
        return Path.home() / "Desktop"

    def escolher_pasta(self, sugestao: Path | None) -> Path | None:
        inicial = _pasta_que_existe(sugestao)
        r = subprocess.run([sys.executable, "-c", _ESCOLHER_PASTA, str(inicial or "")], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        escolha = r.stdout.strip()
        return Path(escolha) if escolha else None

    def abrir_pasta(self, pasta: Path) -> None:
        if WINDOWS:
            os.startfile(pasta)  # noqa: S606 -- abre no Explorer
        else:
            subprocess.Popen(["xdg-open", str(pasta)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def mandar_para_lixeira(self, pasta: Path) -> None:
        """A pasta vai para a Lixeira (dá para recuperar). Só o painel pede, e só pastas que ele mesmo criou."""
        if WINDOWS:
            script = ("Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory("
                      "$env:TAVARES_PASTA, 'OnlyErrorDialogs', 'SendToRecycleBin')")
            subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], check=True,
                           capture_output=True, env={**os.environ, "TAVARES_PASTA": str(pasta)},
                           creationflags=subprocess.CREATE_NO_WINDOW)
            return
        if shutil.which("gio"):
            subprocess.run(["gio", "trash", str(pasta)], check=True, capture_output=True)
            return
        lixeira = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "Trash"
        (lixeira / "files").mkdir(parents=True, exist_ok=True)
        (lixeira / "info").mkdir(parents=True, exist_ok=True)
        destino, n = lixeira / "files" / pasta.name, 2
        while destino.exists():
            destino, n = lixeira / "files" / f"{pasta.name}.{n}", n + 1
        (lixeira / "info" / f"{destino.name}.trashinfo").write_text(
            f"[Trash Info]\nPath={pasta}\nDeletionDate={__import__('datetime').datetime.now():%Y-%m-%dT%H:%M:%S}\n", encoding="utf-8")
        shutil.move(str(pasta), str(destino))

    def mandar_varios_para_lixeira(self, caminhos: list[Path]) -> None:
        """Tarefa 123: arquivos e pastas para a Lixeira de uma vez (cada um dá para recuperar). Só o painel pede, e só o
        que está dentro das pastas que ele mesmo criou."""
        if WINDOWS:
            script = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
                      "foreach ($c in ($env:TAVARES_CAMINHOS -split \"`n\")) { if (-not $c) { continue }; "
                      "if (Test-Path -LiteralPath $c -PathType Container) { [Microsoft.VisualBasic.FileIO.FileSystem]::"
                      "DeleteDirectory($c, 'OnlyErrorDialogs', 'SendToRecycleBin') } elseif (Test-Path -LiteralPath $c) { "
                      "[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($c, 'OnlyErrorDialogs', 'SendToRecycleBin') } }")
            subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], check=True,
                           capture_output=True, env={**os.environ, "TAVARES_CAMINHOS": "\n".join(str(c) for c in caminhos)},
                           creationflags=subprocess.CREATE_NO_WINDOW)
            return
        for caminho in caminhos:
            self.mandar_para_lixeira(caminho)

    def abrir_terminal(self, pasta: Path, config_dir: Path | None, comando: list[str]) -> None:
        """Abre um terminal na pasta rodando o comando (o Claude), na conta pedida (CLAUDE_CONFIG_DIR)."""
        env = dict(os.environ)
        if config_dir:
            env["CLAUDE_CONFIG_DIR"] = str(config_dir)
        if WINDOWS:
            # "start" abre uma janela nova do console, que herda o ambiente (com a conta) deste processo
            subprocess.Popen(["cmd", "/c", "start", "Claude Code", "cmd", "/k", *comando], cwd=pasta, env=env)
            return
        for terminal, args in (("x-terminal-emulator", ["-e"]), ("gnome-terminal", ["--"]), ("konsole", ["-e"])):
            if shutil.which(terminal):
                subprocess.Popen([terminal, *args, *comando], cwd=pasta, env=env,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
        print(f"Aviso: não achei um terminal para abrir. Rode em {pasta}: {' '.join(comando)}", flush=True)

    def acompanhar(self, arquivo: Path, titulo: str) -> None:
        """Abre um terminal que segue o log da etapa ao vivo: o que o Claude escreve e faz aparece enquanto acontece."""
        if WINDOWS:
            caminho = str(arquivo).replace("'", "''")
            script = (f"$Host.UI.RawUI.WindowTitle = '{titulo.replace(chr(39), chr(39) * 2)}'; "
                      "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
                      f"Get-Content -LiteralPath '{caminho}' -Encoding UTF8 -Wait -Tail 400")
            subprocess.Popen(["cmd", "/c", "start", "Acompanhar ao vivo", "powershell", "-NoExit", "-NoProfile", "-Command", script])
            return
        for terminal, args in (("x-terminal-emulator", ["-e"]), ("gnome-terminal", ["--"]), ("konsole", ["-e"])):
            if shutil.which(terminal):
                subprocess.Popen([terminal, *args, "tail", "-n", "400", "-f", str(arquivo)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
        print(f"Aviso: não achei um terminal para abrir. Acompanhe com: tail -f {arquivo}", flush=True)

    def manter_acordado(self, ligado: bool) -> None:
        """Enquanto a fila trabalha, o Windows não suspende (a tela pode apagar). Vale para a linha que pediu."""
        if WINDOWS:
            import ctypes
            ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if ligado else 0))

    def reabrir_o_painel(self, raiz: Path, pid: int, porta: int) -> None:
        """13/11 (pedido do Wedson: "sempre que atualizar, abra de novo sozinho"): um processo à parte, que sobrevive ao
        fechamento do servidor, espera ele sair e abre o ABRIR_PAINEL.bat (servidor/reabrir.py)."""
        cmd = [sys.executable, "-m", "servidor.reabrir", "--pid", str(pid), "--porta", str(porta)]
        saidas = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        if WINDOWS:
            solto = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            try:  # fora do grupo do servidor: o fechamento dele não leva o ajudante junto
                subprocess.Popen(cmd, cwd=raiz, creationflags=solto | 0x01000000, close_fds=True, **saidas)
            except OSError:  # CREATE_BREAKAWAY_FROM_JOB não permitido: solto já basta
                subprocess.Popen(cmd, cwd=raiz, creationflags=solto, close_fds=True, **saidas)
        else:
            subprocess.Popen(cmd, cwd=raiz, start_new_session=True, **saidas)

    def abrir_janela(self, url: str) -> None:
        """Abre o painel numa janela própria, sem barra de endereço: Chrome em modo aplicativo.

        Sem Chrome, usa o Edge (todo Windows tem). Sem os dois, o navegador padrão, com aviso.
        """
        for exe in _navegadores():
            subprocess.Popen([str(exe), f"--app={url}", "--window-size=1440,900"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        print("Aviso: não achei o Chrome nem o Edge; abrindo no navegador padrão (com barra de endereço).", flush=True)
        webbrowser.open(url)


def _navegadores() -> list[Path]:
    """Chrome primeiro (o navegador do Wedson), Edge de reserva."""
    if WINDOWS:
        bases = [os.environ.get(v) for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        candidatos = [Path(b) / "Google" / "Chrome" / "Application" / "chrome.exe" for b in bases if b]
        candidatos += [Path(b) / "Microsoft" / "Edge" / "Application" / "msedge.exe" for b in bases if b]
        return [c for c in candidatos if c.exists()]
    nomes = ("google-chrome", "chromium", "chromium-browser", "microsoft-edge")
    return [Path(exe) for n in nomes if (exe := shutil.which(n))]
