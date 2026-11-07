"""O servidor do painel: API em /api e a tela compilada em /.

Montado por `criar_app`, que recebe a configuração e o adaptador do sistema operacional.
Nos testes, o sistema é um falso; no PC, é o de `servidor.sistema`.
"""
from __future__ import annotations

import asyncio
import secrets
import threading
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from servidor.banco import Banco
from servidor.nomes import nome_de_pasta

HOSTS_LOCAIS = ("127.0.0.1", "localhost")


class Sistema(Protocol):
    """O que o painel pede ao sistema operacional (Windows no PC, Linux para desenvolver)."""

    def area_de_trabalho(self) -> Path: ...

    def escolher_pasta(self, sugestao: Path | None) -> Path | None: ...


@dataclass
class Config:
    pasta_dados: Path
    token: str
    porta: int
    limite_sinal_s: float = 20.0       # sem sinal de vida por mais que isso, o painel desliga
    carencia_inicial_s: float = 120.0  # tempo para a janela abrir e mandar o primeiro sinal
    pasta_tela: Path | None = None     # tela compilada (tela/dist)


# ------------------------------------------------------------------ contratos da API

class Perfil(BaseModel):
    id: int
    nome: str
    pasta_estudio: str


class PerfilNovo(BaseModel):
    nome: str
    pasta_estudio: str

    @field_validator("nome")
    @classmethod
    def nome_preenchido(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Digite um nome para o perfil.")
        if len(v) > 60:
            raise ValueError("Use um nome com até 60 letras.")
        return v

    @field_validator("pasta_estudio")
    @classmethod
    def pasta_completa(cls, v: str) -> str:
        if not Path(v).is_absolute():
            raise ValueError("Escolha a pasta pela janela de pastas (o caminho precisa ser completo).")
        return v


class PedidoDePasta(BaseModel):
    sugestao: str | None = None


class PastaEscolhida(BaseModel):
    pasta: str | None


class Ok(BaseModel):
    ok: bool = True


# ------------------------------------------------------------------ montagem

def criar_app(cfg: Config, sistema: Sistema, ao_desligar: Callable[[], None]) -> FastAPI:
    banco = Banco(cfg.pasta_dados)
    origens = {f"http://{h}:{cfg.porta}" for h in HOSTS_LOCAIS}
    vida = {"inicio": time.monotonic(), "ultimo_sinal": None}
    trava_desligar = threading.Lock()
    desligado = {"feito": False}

    def desligar():
        with trava_desligar:
            if desligado["feito"]:
                return
            desligado["feito"] = True
        ao_desligar()

    async def vigiar_sinal_de_vida():
        passo = max(0.05, min(1.0, cfg.limite_sinal_s / 4))
        while True:
            await asyncio.sleep(passo)
            agora = time.monotonic()
            ultimo = vida["ultimo_sinal"]
            if ultimo is None and agora - vida["inicio"] > cfg.carencia_inicial_s:
                break
            if ultimo is not None and agora - ultimo > cfg.limite_sinal_s:
                break
        desligar()

    @asynccontextmanager
    async def ciclo_de_vida(_app):
        vida["inicio"] = time.monotonic()
        tarefa = asyncio.create_task(vigiar_sinal_de_vida())
        yield
        tarefa.cancel()

    app = FastAPI(title="Tavares Editor", version="0.1.0", lifespan=ciclo_de_vida)

    @app.middleware("http")
    async def so_o_proprio_pc(request: Request, call_next):
        host = request.headers.get("host", "")
        nome, _, porta = host.rpartition(":") if host.count(":") == 1 else (host, "", "")
        if nome not in HOSTS_LOCAIS or (porta and porta != str(cfg.porta)):
            return JSONResponse({"detail": "Acesso permitido só pelo próprio PC."}, status_code=403)
        origem = request.headers.get("origin")
        if origem is not None and origem not in origens:
            return JSONResponse({"detail": "Pedido de outro site recusado."}, status_code=403)
        if request.url.path.startswith("/api"):
            token = request.headers.get("x-tavares-token") or request.query_params.get("t") or ""
            if not secrets.compare_digest(token, cfg.token):
                return JSONResponse({"detail": "Sessão inválida. Abra o painel pelo atalho."}, status_code=403)
        return await call_next(request)

    # -------------------------------------------------------------- perfis

    def ler_perfis():
        with banco.conexao() as c:
            linhas = c.execute("SELECT id, nome, pasta_estudio FROM perfil ORDER BY chave").fetchall()
        return [Perfil(**dict(l)) for l in linhas]

    @app.get("/api/perfis", response_model=list[Perfil], tags=["perfis"])
    def listar_perfis():
        return ler_perfis()

    @app.post("/api/perfis", response_model=Perfil, status_code=201, tags=["perfis"])
    def criar_perfil(novo: PerfilNovo):
        chave = novo.nome.casefold()
        with banco.conexao() as c:
            if c.execute("SELECT 1 FROM perfil WHERE chave = ?", (chave,)).fetchone():
                raise HTTPException(409, f"Já existe um perfil chamado {novo.nome}.")
            try:
                Path(novo.pasta_estudio).mkdir(parents=True, exist_ok=True)
            except OSError as e:
                raise HTTPException(400, f"Não consegui criar a pasta do estúdio: {e.strerror or e}.") from e
            cur = c.execute("INSERT INTO perfil (nome, chave, pasta_estudio) VALUES (?, ?, ?)",
                            (novo.nome, chave, novo.pasta_estudio))
            return Perfil(id=cur.lastrowid, nome=novo.nome, pasta_estudio=novo.pasta_estudio)

    @app.get("/api/perfis/sugestao-de-pasta", response_model=PastaEscolhida, tags=["perfis"])
    def sugerir_pasta(nome: str):
        pasta = sistema.area_de_trabalho() / "Tavares Editor" / "estudio" / nome_de_pasta(nome)
        return PastaEscolhida(pasta=str(pasta))

    # -------------------------------------------------------------- sistema e ciclo de vida

    @app.post("/api/sistema/escolher-pasta", response_model=PastaEscolhida, tags=["sistema"])
    async def escolher_pasta(pedido: PedidoDePasta):
        sugestao = Path(pedido.sugestao) if pedido.sugestao else None
        escolhida = await run_in_threadpool(sistema.escolher_pasta, sugestao)
        return PastaEscolhida(pasta=str(escolhida) if escolhida else None)

    @app.post("/api/sinal-de-vida", response_model=Ok, tags=["sistema"])
    def sinal_de_vida():
        vida["ultimo_sinal"] = time.monotonic()
        return Ok()

    @app.post("/api/sistema/fechar", response_model=Ok, tags=["sistema"])
    def fechar_painel(tarefas: BackgroundTasks):
        tarefas.add_task(desligar)
        return Ok()

    if cfg.pasta_tela and (cfg.pasta_tela / "index.html").exists():
        app.mount("/", StaticFiles(directory=cfg.pasta_tela, html=True), name="tela")

    return app
