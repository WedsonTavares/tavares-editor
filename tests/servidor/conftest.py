"""O painel montado para teste: servidor de verdade, com o sistema do Windows trocado por um falso."""
import threading
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from servidor.app import Config, criar_app

TOKEN = "token-de-teste"
ENDERECO = "http://127.0.0.1:8765"


@dataclass
class SistemaFalso:
    """Faz o papel do Windows: registra o que o painel pediu e devolve respostas combinadas."""
    area_de_trabalho_: Path
    pasta_para_escolher: Path | None = None
    pedidos: list = field(default_factory=list)

    def area_de_trabalho(self) -> Path:
        return self.area_de_trabalho_

    def escolher_pasta(self, sugestao: Path | None) -> Path | None:
        self.pedidos.append(("escolher_pasta", sugestao))
        return self.pasta_para_escolher


@dataclass
class Painel:
    cliente: TestClient
    sistema: SistemaFalso
    desligou: threading.Event
    dados: Path
    raiz: Path


def montar(tmp_path, **config):
    sistema = SistemaFalso(area_de_trabalho_=tmp_path / "Desktop")
    desligou = threading.Event()
    cfg = Config(pasta_dados=tmp_path / "dados", token=TOKEN, porta=8765, **config)
    app = criar_app(cfg, sistema=sistema, ao_desligar=desligou.set)
    return app, sistema, desligou


@pytest.fixture
def painel(tmp_path):
    app, sistema, desligou = montar(tmp_path)
    with TestClient(app, base_url=ENDERECO, headers={"X-Tavares-Token": TOKEN}) as cliente:
        yield Painel(cliente, sistema, desligou, tmp_path / "dados", tmp_path)
