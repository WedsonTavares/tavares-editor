"""Apoio aos testes do servidor: o painel de verdade, com o Windows e o VoiceStudio trocados por falsos."""
import threading
from dataclasses import dataclass, field
from pathlib import Path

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

    def abrir_pasta(self, pasta: Path) -> None:
        self.pedidos.append(("abrir_pasta", pasta))


@dataclass
class VoiceStudioFalso:
    """Faz o papel do VoiceStudio: vozes combinadas, ou fechado."""
    ligado: bool = True
    vozes_: list = field(default_factory=lambda: [{"id": "7de80535", "nome": "IA", "idioma": "pt"},
                                                   {"id": "a1b2c3d4", "nome": "Dini", "idioma": "pt"}])

    def vozes(self) -> list[dict]:
        if not self.ligado:
            from servidor.voicestudio import VoiceStudioFechado
            raise VoiceStudioFechado()
        return self.vozes_

    def amostra(self, voz_id: str) -> tuple[bytes, str]:
        if not self.ligado:
            from servidor.voicestudio import VoiceStudioFechado
            raise VoiceStudioFechado()
        return b"RIFF-amostra-" + voz_id.encode(), "audio/wav"


@dataclass
class Painel:
    cliente: TestClient
    sistema: SistemaFalso
    voicestudio: VoiceStudioFalso
    desligou: threading.Event
    dados: Path
    raiz: Path


def montar(tmp_path, **config):
    sistema = SistemaFalso(area_de_trabalho_=tmp_path / "Desktop")
    desligou = threading.Event()
    cfg = Config(pasta_dados=tmp_path / "dados", token=TOKEN, porta=8765, **config)
    voicestudio = VoiceStudioFalso()
    app = criar_app(cfg, sistema=sistema, ao_desligar=desligou.set, voicestudio=voicestudio)
    app.state.voicestudio_falso = voicestudio
    return app, sistema, desligou


def cliente(app, com_token=True) -> TestClient:
    return TestClient(app, base_url=ENDERECO, headers={"X-Tavares-Token": TOKEN} if com_token else {})
