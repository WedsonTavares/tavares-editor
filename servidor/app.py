"""O servidor do painel: API em /api e a tela compilada em /.

`criar_app` recebe a configuração e os adaptadores dos programas de fora (sistema operacional e
VoiceStudio). Nos testes eles são falsos; no PC, são os de `servidor.sistema` e `servidor.voicestudio`.
"""
from __future__ import annotations

import asyncio
import secrets
import threading
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from servidor.banco import Banco
from servidor.eventos import Eventos

HOSTS_LOCAIS = ("127.0.0.1", "localhost")


class Sistema(Protocol):
    """O que o painel pede ao sistema operacional (Windows no PC, Linux para desenvolver)."""

    def area_de_trabalho(self) -> Path: ...

    def escolher_pasta(self, sugestao: Path | None) -> Path | None: ...

    def abrir_pasta(self, pasta: Path) -> None: ...

    def abrir_terminal(self, pasta: Path, config_dir: Path | None, comando: list[str]) -> None: ...

    def manter_acordado(self, ligado: bool) -> None: ...

    def acompanhar(self, arquivo: Path, titulo: str) -> None: ...

    def mandar_para_lixeira(self, pasta: Path) -> None: ...

    def mandar_varios_para_lixeira(self, caminhos: list[Path]) -> None: ...  # tarefa 123


class VoiceStudio(Protocol):
    def vozes(self) -> list[dict]: ...

    def amostra(self, voz_id: str) -> tuple[bytes, str]: ...

    def transcrever(self, arquivo: Path) -> str: ...


class Claude(Protocol):
    def rodar(self, pedido, ao_evento: Callable[[str], None]): ...

    def parar(self) -> None: ...


@dataclass
class Config:
    pasta_dados: Path
    token: str
    porta: int
    limite_sinal_s: float = 20.0       # sem sinal de vida por mais que isso, o painel desliga
    carencia_inicial_s: float = 120.0  # tempo para a janela abrir e mandar o primeiro sinal
    pasta_tela: Path | None = None     # tela compilada (tela/dist)
    pasta_skills: Path | None = None   # skills que vêm com o painel (skills/): cada conta do Claude enxerga estas


@dataclass
class Contexto:
    """O que as rotas compartilham."""
    cfg: Config
    banco: Banco
    sistema: Sistema
    voicestudio: VoiceStudio
    claude: Claude
    eventos: Eventos
    pastas_escolhidas: set[Path] = field(default_factory=set)  # vindas da janela de pastas nesta sessão
    contas: "object" = None  # servidor.contas.Contas
    motores: "object" = None  # servidor.motores.ExecutorDeMotor
    conferente: "object" = None  # servidor.conferencia_video.ConferenteDeVideo
    fila: "object" = None    # servidor.fila.Fila
    etapas: "object" = None  # servidor.etapas.Etapas
    programas: "object" = None  # servidor.programas.Programas
    atualizador: "object" = None  # servidor.atualizacao.Atualizador
    google: "object" = None  # servidor.youtube.GoogleHTTP (a YouTube Data API)
    ytdlp: "object" = None   # servidor.ytdlp.YtdlpDeVerdade (a busca interna do YouTube)
    sugestoes: "object" = None  # servidor.seo.SugestoesDoYouTube (o autocompletar, para o SEO do pacote)
    mineradora: "object" = None  # servidor.mineracao.Mineradora (a pesquisa de nichos, ao lado da fila)
    conversas: "object" = None   # servidor.conversa.Conversas (a Conversa do Inspetor, ao lado da fila)
    comfyui: "object" = None     # servidor.comfyui.ComfyUILocal (tarefa 61b: as figurinhas do Atlas)
    busca_do_dia: "object" = None  # servidor.busca_do_dia.BuscaDoDia (tarefa 84: o que está quente agora, ao lado da fila)


class CicloDeVida:
    """O painel só vive com a janela aberta: sem sinal de vida, desliga (uma vez só)."""

    def __init__(self, cfg: Config, ao_desligar: Callable[[], None], antes_de_desligar: Callable[[], None] = lambda: None):
        self.cfg = cfg
        self._ao_desligar = ao_desligar
        self._antes = antes_de_desligar  # para a fila e o Claude na hora, antes de o servidor encerrar
        self._inicio = time.monotonic()
        self._ultimo_sinal: float | None = None
        self._trava = threading.Lock()
        self._desligado = False

    def sinal(self) -> None:
        self._ultimo_sinal = time.monotonic()

    def desligar(self) -> None:
        with self._trava:
            if self._desligado:
                return
            self._desligado = True
        self._antes()
        self._ao_desligar()

    def _passou_do_limite(self) -> bool:
        agora = time.monotonic()
        if self._ultimo_sinal is None:
            return agora - self._inicio > self.cfg.carencia_inicial_s
        return agora - self._ultimo_sinal > self.cfg.limite_sinal_s

    async def vigiar(self) -> None:
        self._inicio = time.monotonic()
        passo = max(0.05, min(1.0, self.cfg.limite_sinal_s / 4))
        while not self._passou_do_limite():
            await asyncio.sleep(passo)
        self.desligar()


def _campo(erro: dict) -> str:
    return ".".join(str(p) for p in erro.get("loc", ())[1:]) or "pedido"


def _erro_em_portugues(erro: dict) -> str:
    tipo, msg = erro.get("type", ""), erro.get("msg", "")
    if tipo == "value_error":
        return msg.removeprefix("Value error, ")
    if tipo == "missing":
        return f"Falta preencher: {_campo(erro)}."
    if tipo == "literal_error":
        return f"Valor não aceito em {_campo(erro)}."
    return f"Valor inválido em {_campo(erro)}."


def criar_app(cfg: Config, sistema: Sistema, ao_desligar: Callable[[], None],
              voicestudio: VoiceStudio | None = None, claude: Claude | None = None, motores=None, conferente=None,
              programas=None, atualizador=None, google=None, ytdlp=None, sugestoes=None, comfyui=None) -> FastAPI:
    from servidor.contas import Contas
    from servidor.etapas import Etapas
    from servidor.fila import Fila
    from servidor.rotas import contas as rotas_contas
    from servidor.rotas import estudio, perfis, videos
    from servidor.rotas import atualizacao as rotas_atualizacao
    from servidor.rotas import metricas as rotas_metricas
    from servidor.rotas import migracao as rotas_migracao
    from servidor.rotas import apagar as rotas_apagar
    from servidor.rotas import busca_do_dia as rotas_busca_do_dia
    from servidor.rotas import conversa as rotas_conversa
    from servidor.rotas import pesquisas as rotas_pesquisas
    from servidor.rotas import programas as rotas_programas
    from servidor.rotas import sistema as rotas_sistema
    from servidor.rotas import versao_em_ingles as rotas_versao_em_ingles  # tarefa 119
    from servidor.rotas import videos_de_sucesso as rotas_videos_de_sucesso  # tarefa 120

    if voicestudio is None:
        from servidor.voicestudio import VoiceStudioLocal
        voicestudio = VoiceStudioLocal()
    if claude is None:
        from servidor.claude import ExecutorClaude
        claude = ExecutorClaude()
    ctx = Contexto(cfg=cfg, banco=Banco(cfg.pasta_dados), sistema=sistema, voicestudio=voicestudio,
                   claude=claude, eventos=Eventos())
    if motores is None:
        from servidor.motores import ExecutorDeMotor
        motores = ExecutorDeMotor()
    ctx.motores = motores
    if conferente is None:
        from servidor.conferencia_video import ConferenteDeVideo
        conferente = ConferenteDeVideo()
    ctx.conferente = conferente
    if programas is None:
        from servidor.programas import Programas
        programas = Programas()
    ctx.programas = programas
    if atualizador is None:
        from servidor.atualizacao import Atualizador
        atualizador = Atualizador()
    if getattr(atualizador, "guardar_em", False) is None:  # tarefa 49: a mudança feita no PC fica guardada nos dados
        atualizador.guardar_em = cfg.pasta_dados / "mudancas-guardadas"
    ctx.atualizador = atualizador
    if google is None:
        from servidor.youtube import GoogleHTTP
        google = GoogleHTTP()
    ctx.google = google
    if ytdlp is None:
        from servidor.ytdlp import YtdlpDeVerdade
        ytdlp = YtdlpDeVerdade()
    ctx.ytdlp = ytdlp
    if comfyui is None:  # tarefa 61b: o ComfyUI do D:, ligado só para preparar as figurinhas do Atlas
        from servidor.comfyui import ComfyUILocal
        comfyui = ComfyUILocal()
    ctx.comfyui = comfyui
    if sugestoes is None:
        from servidor.seo import SugestoesDoYouTube
        sugestoes = SugestoesDoYouTube()
    ctx.sugestoes = sugestoes
    ctx.contas = Contas(ctx.banco, cfg.pasta_dados, pasta_skills=cfg.pasta_skills)
    ctx.contas.ligar_pastas()  # contas cadastradas antes de as skills virem com o painel
    ctx.etapas = Etapas(ctx)
    from servidor.claude import ExecutorClaude
    from servidor.conversa import Conversas
    from servidor.mineracao import Mineradora

    def executor_proprio():
        """A pesquisa e a conversa rodam ao lado da fila: no Claude de verdade, cada uma num processo próprio;
        o falso dos testes é o mesmo objeto."""
        return ExecutorClaude() if isinstance(claude, ExecutorClaude) else claude

    ctx.mineradora = Mineradora(ctx, executor_proprio())
    ctx.mineradora.ao_abrir()
    ctx.etapas.narracao_antes_nos_videos_parados()  # tarefa 121: o vídeo do Atlas novo parado no roteiro entra na ordem nova
    ctx.conversas = Conversas(ctx, executor_proprio())
    from servidor.busca_do_dia import BuscaDoDia
    ctx.busca_do_dia = BuscaDoDia(ctx, executor_proprio())
    ctx.fila = Fila(ctx.banco, ctx.eventos, ctx.etapas.executar_item, ao_fechar=claude.parar,
                    ao_ocioso=ctx.etapas.retomar_esperando_conta, manter_acordado=sistema.manter_acordado)

    def parar_tudo():
        ctx.fila.fechar()
        ctx.motores.parar()
        ctx.programas.parar()
        ctx.mineradora.parar()
        ctx.conversas.parar()
        ctx.busca_do_dia.parar()
        ctx.eventos.encerrar()

    ciclo = CicloDeVida(cfg, ao_desligar, antes_de_desligar=parar_tudo)
    origens = {f"http://{h}:{cfg.porta}" for h in HOSTS_LOCAIS}
    hosts = {f"{h}:{cfg.porta}" for h in HOSTS_LOCAIS}
    token_esperado = cfg.token.encode()

    @asynccontextmanager
    async def ciclo_de_vida(_app):
        ctx.fila.abrir()
        tarefa = asyncio.create_task(ciclo.vigiar())
        yield
        tarefa.cancel()
        parar_tudo()  # nada fica rodando com o painel fechado

    # Sem /docs, /redoc nem /openapi.json: tudo que é da API exige o token.
    app = FastAPI(title="Tavares Editor", version="0.1.0", lifespan=ciclo_de_vida,
                  docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def so_o_proprio_pc(request: Request, call_next):
        if request.headers.get("host", "") not in hosts:
            return JSONResponse({"detail": "Acesso permitido só pelo próprio PC."}, status_code=403)
        origem = request.headers.get("origin")
        if origem is not None and origem not in origens:
            return JSONResponse({"detail": "Pedido de outro site recusado."}, status_code=403)
        if request.url.path.startswith("/api"):
            # na URL (?t=) só para o que o navegador carrega sozinho: áudio e vídeo nas tags <audio>/<video>
            token = request.headers.get("x-tavares-token") or request.query_params.get("t") or ""
            if not secrets.compare_digest(token.encode(), token_esperado):
                return JSONResponse({"detail": "Sessão inválida. Abra o painel pelo atalho."}, status_code=403)
        return await call_next(request)

    @app.exception_handler(RequestValidationError)
    async def validacao_em_portugues(_request: Request, exc: RequestValidationError):
        return JSONResponse({"detail": " ".join(_erro_em_portugues(e) for e in exc.errors())}, status_code=422)

    app.include_router(perfis.rotas(ctx))
    app.include_router(estudio.rotas(ctx))
    app.include_router(videos.rotas(ctx))
    app.include_router(rotas_contas.rotas(ctx))
    app.include_router(rotas_programas.rotas(ctx))
    app.include_router(rotas_migracao.rotas(ctx))
    app.include_router(rotas_atualizacao.rotas(ctx))
    app.include_router(rotas_metricas.rotas(ctx))
    app.include_router(rotas_pesquisas.rotas(ctx))
    app.include_router(rotas_apagar.rotas(ctx))
    app.include_router(rotas_busca_do_dia.rotas(ctx))
    app.include_router(rotas_conversa.rotas(ctx))
    app.include_router(rotas_sistema.rotas(ctx, ciclo))
    app.include_router(rotas_versao_em_ingles.rotas(ctx))
    app.include_router(rotas_videos_de_sucesso.rotas(ctx))

    if cfg.pasta_tela and (cfg.pasta_tela / "index.html").exists():
        app.mount("/", StaticFiles(directory=cfg.pasta_tela, html=True), name="tela")

    return app
