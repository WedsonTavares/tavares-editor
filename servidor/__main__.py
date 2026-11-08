"""Liga o painel: escolhe a porta, cria o token da sessão, sobe o servidor e abre a janela.

    python -m servidor               abre a janela do painel (Chrome em modo aplicativo)
    python -m servidor --sem-janela  só mostra o endereço (para desenvolver)
"""
import argparse
import secrets
import socket
import threading
import time
from pathlib import Path

import uvicorn

from servidor.app import Config, criar_app
from servidor.sistema import SistemaDoComputador, pasta_de_dados

RAIZ = Path(__file__).resolve().parents[1]


def porta_livre(preferida: int = 8765) -> int:
    for porta in range(preferida, preferida + 20):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", porta))
                return porta
            except OSError:
                continue
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    ap = argparse.ArgumentParser(description="Painel Tavares Editor")
    ap.add_argument("--sem-janela", action="store_true", help="não abre a janela; só mostra o endereço")
    args = ap.parse_args()

    sistema = SistemaDoComputador()
    porta = porta_livre()
    token = secrets.token_urlsafe(32)
    servidor: uvicorn.Server | None = None

    def desligar():
        print("Janela do painel fechada: desligando.", flush=True)
        if servidor is not None:
            servidor.should_exit = True

    cfg = Config(pasta_dados=pasta_de_dados(), token=token, porta=porta, pasta_tela=RAIZ / "tela" / "dist",
                 pasta_skills=RAIZ / "skills")
    app = criar_app(cfg, sistema=sistema, ao_desligar=desligar)
    servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=porta, log_level="warning"))
    url = f"http://127.0.0.1:{porta}/?t={token}"

    def abrir_quando_pronto():
        while not servidor.started:
            time.sleep(0.1)
        if args.sem_janela:
            print(f"Painel pronto em {url}", flush=True)
        else:
            sistema.abrir_janela(url)

    threading.Thread(target=abrir_quando_pronto, daemon=True).start()
    print(f"Tavares Editor ligado em http://127.0.0.1:{porta}. Feche a janela do painel para desligar.", flush=True)
    servidor.run()


if __name__ == "__main__":
    main()
