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

    def abrir_janela(self, url: str) -> None:
        """Abre o painel numa janela própria (Edge em modo aplicativo); sem Edge, no navegador padrão."""
        if WINDOWS:
            for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
                edge = Path(base or "") / "Microsoft" / "Edge" / "Application" / "msedge.exe"
                if base and edge.exists():
                    subprocess.Popen([str(edge), f"--app={url}", "--window-size=1440,900", "--new-window"])
                    return
        else:
            for nome in ("microsoft-edge", "google-chrome", "chromium", "chromium-browser"):
                exe = shutil.which(nome)
                if exe:
                    subprocess.Popen([exe, f"--app={url}", "--window-size=1440,900"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
        webbrowser.open(url)
