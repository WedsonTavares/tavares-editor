"""Processos que o painel abre (Claude Code, motores de vídeo): começar num grupo próprio e encerrar inteiros.

Nada pode ficar rodando com o painel fechado, nem os processos que o Claude ou o FFmpeg abrem por baixo.
"""
import os
import platform
import signal
import subprocess

WINDOWS = platform.system() == "Windows"

# para encerrar a árvore inteira depois: grupo de processos (Linux) ou grupo de console (Windows)
GRUPO_PROPRIO = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}


def juntar(*opcoes: dict) -> dict:
    """Junta opções do Popen. No Windows, várias mexem em creationflags (grupo próprio, sem janela): elas se somam,
    porque repetir a chave faz o Popen recusar."""
    juntas: dict = {}
    for o in opcoes:
        for chave, valor in o.items():
            juntas[chave] = juntas.get(chave, 0) | valor if chave == "creationflags" else valor
    return juntas


def encerrar_arvore(proc: subprocess.Popen) -> None:
    """Encerra o processo e tudo o que ele abriu, sem deixar órfão."""
    if proc.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        proc.wait(5)
    except subprocess.TimeoutExpired:
        if not WINDOWS:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
        proc.kill()
