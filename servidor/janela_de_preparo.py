"""A janela da abertura depois de um Atualizar (pedido do Wedson em 12/11: "uma telinha de atualização mais moderninha,
uma barrinha verde de carregamento, como padrão que é, só para não ficar o prompt aparecendo").

Quando a versão nova muda as bibliotecas do Python ou a tela, o ABRIR_PAINEL.bat prepara isso antes de abrir o painel
(`python -m servidor.instalador --preparar`). Antes, a saída do pip e do pnpm corria no console. Agora o console sai da
frente e aparece esta janela, com a barra do Windows e o passo de agora. O que os programas escrevem vai para
`.venv/ultima-preparacao.log`, e a janela aponta esse arquivo se algo der errado.

Sem nada a preparar, nenhuma janela aparece: o painel abre direto, como antes. Sem o tkinter, fica o console de antes.
"""
import math
import os
import queue
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable

from servidor.instalador import RAIZ, EstadoDoPainel, Instalador
from servidor.programas import SEM_JANELA

# o que a janela diz em cada passo e os segundos típicos dele no pcprincipal, que dão a parte de cada um na barra
PASSOS = {"pip": ("Atualizando as bibliotecas do Python", 40),
          "install": ("Baixando as bibliotecas da tela", 20),
          "build": ("Compilando a tela", 15)}
LOG = "ultima-preparacao.log"


def plano(estado: EstadoDoPainel) -> list[str]:
    """Os passos que a abertura vai rodar, na ordem do Instalador.preparar."""
    passos = ["pip"] if estado.python.exists() and estado.precisa_ambiente() else []
    return passos + (["install", "build"] if estado.precisa_tela() else [])


class Barra:
    """Onde a barra está, de 0 a 1. Cada passo tem a sua parte, do tamanho do tempo típico dele. Durante o passo, a barra
    anda sempre, cada vez mais devagar, sem passar de 90% da parte; quando o passo seguinte começa, ela vai para ele."""

    def __init__(self, passos: list[str]):
        self.tempos = [PASSOS[p][1] for p in passos]
        total = sum(self.tempos) or 1
        self.inicios = [sum(self.tempos[:i]) / total for i in range(len(self.tempos))]
        self.partes = [t / total for t in self.tempos]
        self.passo, self.desde = -1, 0.0

    def comecar(self, passo: int, agora: float) -> None:
        if passo < len(self.tempos):
            self.passo, self.desde = passo, agora

    def valor(self, agora: float) -> float:
        if self.passo < 0:
            return 0.0
        andou = 1 - math.exp(-max(agora - self.desde, 0) / self.tempos[self.passo])
        return self.inicios[self.passo] + self.partes[self.passo] * 0.9 * andou


class ExecutorComRegistro:
    """Roda cada comando do preparo com a saída num arquivo, em vez do console, e avisa a janela de qual passo começou."""

    def __init__(self, log: Path, avisar: Callable[[int], None]):
        self.log, self.avisar, self.vez = log, avisar, 0

    def __call__(self, comando: list[str], pasta: Path) -> int:
        self.avisar(self.vez)
        self.vez += 1
        with self.log.open("a", encoding="utf-8") as f:
            f.write(f"\n> {' '.join(comando)}\n")
        return self.rodar(comando, pasta)

    def rodar(self, comando: list[str], pasta: Path) -> int:
        with self.log.open("ab") as f:
            try:  # sem nada a digitar: um programa que pergunte algo falha em vez de esperar, escondido
                return subprocess.run(comando, cwd=pasta, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT,
                                      **SEM_JANELA).returncode
            except OSError as e:
                f.write(f"Não consegui rodar {comando[0]}: {e}\n".encode("utf-8"))
                return 1


def preparar_com_janela(raiz: Path = RAIZ, novo: Callable[..., Instalador] = Instalador, janela=None) -> int:
    """O `--preparar` da abertura. O trabalho roda numa linha à parte; a janela, na principal (o tkinter exige)."""
    passos = plano(EstadoDoPainel(raiz))
    if janela is None:
        try:
            import tkinter  # noqa: F401
            janela = _janela_do_windows
        except ImportError:
            passos = []  # sem tkinter, como antes: a saída no console
    if not passos:
        return novo(raiz).preparar()  # nada a preparar (só confere o atalho): abre direto, sem janela

    log = raiz / ".venv" / LOG
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(f"Preparo da versão nova, {time.strftime('%d/%m/%Y %H:%M')}\n", encoding="utf-8")
    fila: queue.Queue = queue.Queue()
    mensagens: list[str] = []

    def trabalho() -> None:
        try:
            executar = ExecutorComRegistro(log, lambda i: fila.put(("passo", i)))
            codigo = novo(raiz, escrever=mensagens.append, executar=executar).preparar()
        except Exception as e:  # noqa: BLE001 (a janela não pode ficar presa na barra)
            mensagens.append(f"Erro inesperado: {e}")
            codigo = 1
        fila.put(("fim", codigo))

    linha = threading.Thread(target=trabalho, daemon=True)
    linha.start()
    codigo = janela(passos, fila, log, mensagens)
    linha.join()
    return codigo


def _console(mostrar: bool) -> None:
    """Tira da frente (ou traz de volta) o console do ABRIR_PAINEL. No Windows Terminal, tirar da frente é minimizar: ele
    fica na barra de tarefas, como o console do servidor."""
    if os.name != "nt":
        return
    import ctypes
    janela = ctypes.windll.kernel32.GetConsoleWindow()
    if janela:
        ctypes.windll.user32.ShowWindow(janela, 9 if mostrar else 0)  # SW_RESTORE ou SW_HIDE


def _janela_do_windows(passos: list[str], fila: queue.Queue, log: Path, mensagens: list[str]) -> int:
    import tkinter as tk
    from tkinter import ttk

    if os.name == "nt":
        try:  # letras nítidas na tela com zoom do Windows
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    _console(False)
    branco, texto, cinza = "#ffffff", "#1f1f1f", "#5f6368"
    jan = tk.Tk()
    jan.title("Tavares Editor")
    jan.resizable(False, False)
    jan.configure(bg=branco)
    try:
        jan.iconbitmap(str(RAIZ / "instalador" / "tavares.ico"))
    except tk.TclError:
        pass
    estilo = ttk.Style(jan)
    if "vista" in estilo.theme_names():
        estilo.theme_use("vista")  # a barra verde do Windows
    estilo.configure("Fundo.TFrame", background=branco)
    estilo.configure("Titulo.TLabel", background=branco, foreground=texto, font=("Segoe UI Semibold", 13))
    estilo.configure("Passo.TLabel", background=branco, foreground=texto, font=("Segoe UI", 10))
    estilo.configure("Dica.TLabel", background=branco, foreground=cinza, font=("Segoe UI", 9))

    quadro = ttk.Frame(jan, style="Fundo.TFrame", padding=(28, 22, 28, 22))
    quadro.pack(fill="both", expand=True)
    ttk.Label(quadro, text="Atualizando o Tavares Editor", style="Titulo.TLabel").pack(anchor="w")
    ttk.Label(quadro, text="Instalando a versão nova. Leva um ou dois minutos, só desta vez.",
              style="Dica.TLabel").pack(anchor="w", pady=(2, 18))
    passo = ttk.Label(quadro, text="Preparando…", style="Passo.TLabel")
    passo.pack(anchor="w")
    barra = ttk.Progressbar(quadro, orient="horizontal", mode="determinate", maximum=1000, length=440)
    barra.pack(fill="x", pady=(6, 4))
    rodape = ttk.Frame(quadro, style="Fundo.TFrame")
    rodape.pack(fill="x")
    porcento = ttk.Label(rodape, text="0%", style="Dica.TLabel")
    porcento.pack(side="right")
    detalhe = ttk.Label(quadro, text="", style="Dica.TLabel", justify="left")
    fechar = ttk.Button(quadro, text="Fechar", command=jan.destroy)

    jan.protocol("WM_DELETE_WINDOW", lambda: None)  # no meio do preparo, fechar a janela deixaria o painel pela metade
    jan.update_idletasks()
    x = (jan.winfo_screenwidth() - jan.winfo_reqwidth()) // 2
    y = (jan.winfo_screenheight() - jan.winfo_reqheight()) // 3
    jan.geometry(f"+{x}+{y}")
    jan.lift()
    jan.focus_force()

    medidor, situacao = Barra(passos), {"codigo": None, "mostrado": 0.0}

    def mostrar(valor: float) -> None:
        valor = max(valor, situacao["mostrado"])
        situacao["mostrado"] = valor
        barra["value"] = valor * 1000
        porcento.configure(text=f"{valor:.0%}")

    def acompanhar() -> None:
        try:
            while True:
                tipo, valor = fila.get_nowait()
                if tipo == "passo":
                    medidor.comecar(valor, time.monotonic())
                    if valor < len(passos):
                        passo.configure(text=PASSOS[passos[valor]][0] + "…")
                else:
                    situacao["codigo"] = valor
        except queue.Empty:
            pass
        if situacao["codigo"] is None:
            mostrar(medidor.valor(time.monotonic()))
            jan.after(50, acompanhar)
        elif situacao["codigo"] == 0:
            mostrar(1.0)
            passo.configure(text="Pronto. Abrindo o painel…")
            jan.after(700, jan.destroy)
        else:
            passo.configure(text="Não deu para terminar a atualização.")
            avisos = [m for m in mensagens if m.strip() and not any(p in m for p in ("Atualizando", "Compilando", "Atalho"))][-2:]
            detalhe.configure(text=" ".join(avisos + [f"O que os programas escreveram está em {log}."]),
                              wraplength=barra.winfo_width())  # a largura da barra, já com o zoom do Windows
            detalhe.pack(anchor="w", pady=(10, 0))
            fechar.pack(anchor="e", pady=(14, 0))
            jan.protocol("WM_DELETE_WINDOW", jan.destroy)

    jan.after(50, acompanhar)
    jan.mainloop()
    codigo = situacao["codigo"] if situacao["codigo"] is not None else 1
    if codigo != 0:  # o ABRIR_PAINEL mostra o aviso dele e espera uma tecla: o console volta, com o que deu errado
        _console(True)
        print(*mensagens, sep="\n")
        try:
            print("".join(log.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)[-15:]))
        except OSError:
            pass
    return codigo
