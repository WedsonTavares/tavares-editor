"""Apoio aos testes do servidor: o painel de verdade, com o Windows e o VoiceStudio trocados por falsos."""
import json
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

    def abrir_terminal(self, pasta: Path, config_dir: Path | None, comando: list[str]) -> None:
        self.pedidos.append(("abrir_terminal", pasta, config_dir, comando))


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


PERGUNTAS = {"perguntas": [
    {"id": "Q1", "titulo": "Gancho", "texto": "Qual começo?", "opcoes": ["Pergunta do título", "Número que surpreende"],
     "recomendacao": "Pergunta do título"},
    {"id": "Q2", "titulo": "Duração", "texto": "Quantos segundos?", "recomendacao": "Uns 90 segundos"},
]}


PROJETO_MAPA = {"titulo": "Piratas", "cenas": [
    {"id": "S01", "texto": "Roma tinha piratas no mar.", "fala": "Roma tinha piratas no mar.", "camera": [16.0, 37.8, 1.15],
     "elementos": [{"tipo": "territorio", "camada": "roma_67ac", "fica": True}]},
    {"id": "S02", "texto": "Em 3 meses acabou.", "fala": "Em três meses acabou.", "camera": [12.7, 41.3, 2.4],
     "elementos": [{"tipo": "faixa", "texto": "3 MESES", "em": ":meses", "y": 520}]},
]}


@dataclass
class MotorFalso:
    """Faz o papel dos motores de vídeo: desenha os quadros pedidos (PNGs de mentira) ou falha."""
    ok: bool = True
    chamadas: list = field(default_factory=list)

    def rodar(self, motor, pasta, args, ao_progresso):
        from servidor.motores import ResultadoMotor
        self.chamadas.append((motor, pasta, list(args)))
        if not self.ok:
            return ResultadoMotor(ok=False, mensagem="O motor parou: projeto com elemento desconhecido.")
        destino = pasta / "quadro-chave"
        destino.mkdir(exist_ok=True)
        for i in range(3):
            ao_progresso({"fase": "quadros", "feito": i + 1, "total": 3})
            (destino / f"quadro_{i + 1:02d}.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        return ResultadoMotor(ok=True)

    def parar(self):
        pass


@dataclass
class ClaudeFalso:
    """Faz o papel do Claude Code. Cada chamada segue o próximo cenário da lista (o último se repete):
    "escreve" (roteiro e contexto), "sem_roteiro", "sem_contexto", "falha", "lento" (espera `liberar`),
    "pergunta" (grava perguntas.json e para), "pergunta_invalida", "limite" (bate no limite de uso da conta),
    "projeto" (projeto de cenas do mapa) ou "projeto_invalido"."""
    cenarios: list = field(default_factory=lambda: ["escreve"])
    chamadas: list = field(default_factory=list)
    liberar: threading.Event = field(default_factory=threading.Event)
    parado: threading.Event = field(default_factory=threading.Event)

    def parar(self):
        """O painel fechou: interrompe o que estiver rodando."""
        self.parado.set()
        self.liberar.set()

    def rodar(self, pedido, ao_evento):
        from servidor.claude import ResultadoClaude
        cenario = self.cenarios[min(len(self.chamadas), len(self.cenarios) - 1)]
        self.chamadas.append(pedido)
        ao_evento("Lendo o contexto do canal e do vídeo")
        if cenario == "lento":
            self.liberar.wait(10)
        if cenario == "falha":
            return ResultadoClaude(ok=False, sessao="sessao-1", mensagem="O Claude parou no meio.")
        if cenario == "limite":
            from datetime import datetime, timedelta
            return ResultadoClaude(ok=False, sessao="sessao-1", mensagem="5-hour limit reached ∙ resets 3pm",
                                   limite=True, renova_em=datetime.now() + timedelta(hours=2))
        if cenario == "pergunta":
            (pedido.pasta / "perguntas.json").write_text(json.dumps(PERGUNTAS, ensure_ascii=False), encoding="utf-8")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario == "pergunta_invalida":
            (pedido.pasta / "perguntas.json").write_text('{"perguntas": "isso não é uma lista"}', encoding="utf-8")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario in ("projeto", "projeto_invalido"):
            projeto = PROJETO_MAPA if cenario == "projeto" else {"titulo": "sem cenas"}
            (pedido.pasta / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Projeto de cenas escrito.\n")
            return ResultadoClaude(ok=True, sessao="sessao-1")
        if cenario in ("escreve", "lento", "sem_contexto"):
            (pedido.pasta / "roteiro.md").write_text("# Roteiro\n\nTexto do roteiro.\n", encoding="utf-8")
        if cenario in ("escreve", "lento", "sem_roteiro"):
            with open(pedido.pasta / "CONTEXTO.md", "a", encoding="utf-8") as f:
                f.write("\n- Roteiro escrito pelo Claude.\n")
        return ResultadoClaude(ok=True, sessao="sessao-1")


@dataclass
class Painel:
    cliente: TestClient
    sistema: SistemaFalso
    voicestudio: VoiceStudioFalso
    claude: "ClaudeFalso"
    desligou: threading.Event
    dados: Path
    raiz: Path


def montar(tmp_path, claude=None, motores=None, **config):
    sistema = SistemaFalso(area_de_trabalho_=tmp_path / "Desktop")
    desligou = threading.Event()
    cfg = Config(pasta_dados=tmp_path / "dados", token=TOKEN, porta=8765, **config)
    voicestudio = VoiceStudioFalso()
    claude = claude or ClaudeFalso()
    motores = motores or MotorFalso()
    app = criar_app(cfg, sistema=sistema, ao_desligar=desligou.set, voicestudio=voicestudio, claude=claude, motores=motores)
    app.state.voicestudio_falso = voicestudio
    app.state.claude_falso = claude
    app.state.motor_falso = motores
    return app, sistema, desligou


def cliente(app, com_token=True) -> TestClient:
    return TestClient(app, base_url=ENDERECO, headers={"X-Tavares-Token": TOKEN} if com_token else {})
