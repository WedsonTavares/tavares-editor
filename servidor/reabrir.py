"""Reabre o painel depois do Atualizar (pedido do Wedson em 13/11: "sempre que atualizar, abra de novo sozinho; hoje tenho
que fazer manualmente a abertura do editor sempre que atualizo").

O servidor que aplicou a atualização chama este ajudante num processo à parte e fecha. O ajudante espera aquele processo
sair e a porta do painel ficar livre, e abre o ABRIR_PAINEL.bat, o mesmo caminho do atalho: ele prepara o que a versão nova
mudou (com a janela da barra verde) e liga o servidor, que abre a janela do painel.

    python -m servidor.reabrir --pid 1234 --porta 8765
"""
import argparse
import os
import socket
import subprocess
import time
from pathlib import Path
from typing import Callable

RAIZ = Path(__file__).resolve().parents[1]
ESPERA_MAXIMA_S = 60  # o servidor antigo fecha em segundos; depois disso, abre assim mesmo


def _vivo(pid: int) -> bool:
    if os.name == "nt":
        import ctypes
        sincronizar, ainda_rodando = 0x00100000, 0x102  # SYNCHRONIZE, WAIT_TIMEOUT
        h = ctypes.windll.kernel32.OpenProcess(sincronizar, False, pid)
        if not h:
            return False
        try:
            return ctypes.windll.kernel32.WaitForSingleObject(h, 0) == ainda_rodando
        finally:
            ctypes.windll.kernel32.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _porta_livre(porta: int) -> bool:
    if not porta:
        return True
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", porta))
            return True
        except OSError:
            return False


def abrir_de_verdade(raiz: Path) -> None:
    """O ABRIR_PAINEL.bat numa janela de console nova, como o atalho da Área de Trabalho."""
    if os.name == "nt":
        subprocess.Popen(["cmd", "/c", "start", "", str(raiz / "ABRIR_PAINEL.bat")], cwd=raiz,
                         creationflags=subprocess.CREATE_NO_WINDOW)


def esperar_e_abrir(pid: int, porta: int, raiz: Path = RAIZ, abrir: Callable[[Path], None] = abrir_de_verdade,
                    espera_maxima: float = ESPERA_MAXIMA_S) -> None:
    fim = time.monotonic() + espera_maxima
    while time.monotonic() < fim and (_vivo(pid) or not _porta_livre(porta)):
        time.sleep(0.25)
    abrir(raiz)


def main() -> None:
    ap = argparse.ArgumentParser(description="Reabre o painel depois do Atualizar")
    ap.add_argument("--pid", type=int, required=True, help="o servidor antigo, que tem de sair antes")
    ap.add_argument("--porta", type=int, default=0, help="a porta do painel, que tem de ficar livre")
    args = ap.parse_args()
    esperar_e_abrir(args.pid, args.porta)


if __name__ == "__main__":
    main()
