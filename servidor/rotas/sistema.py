"""Pedidos ao sistema operacional e ciclo de vida do painel."""
import os
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from servidor.estudio import dentro_de, normalizar


class PedidoDePasta(BaseModel):
    sugestao: str | None = None


class PastaEscolhida(BaseModel):
    pasta: str | None


class PastaParaAbrir(BaseModel):
    pasta: str


class Ok(BaseModel):
    ok: bool = True


def pastas_do_painel(ctx) -> list[Path]:
    """Pastas que o painel pode abrir: estúdios dos perfis e nichos que ficam fora deles."""
    with ctx.banco.conexao() as con:
        estudios = [Path(r[0]) for r in con.execute("SELECT pasta_estudio FROM perfil")]
        nichos = [Path(r[0]) for r in con.execute("SELECT pasta FROM nicho")]
    return estudios + nichos


def rotas(ctx, ciclo) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["sistema"])

    @r.post("/sistema/escolher-pasta", response_model=PastaEscolhida)
    async def escolher_pasta(pedido: PedidoDePasta):
        sugestao = Path(pedido.sugestao) if pedido.sugestao else None
        escolhida = await run_in_threadpool(ctx.sistema.escolher_pasta, sugestao)
        if not escolhida:
            return PastaEscolhida(pasta=None)
        escolhida = normalizar(escolhida)
        ctx.pastas_escolhidas.add(escolhida)
        return PastaEscolhida(pasta=str(escolhida))

    @r.post("/sistema/abrir-pasta", response_model=Ok)
    async def abrir_pasta(pedido: PastaParaAbrir):
        pasta = normalizar(pedido.pasta)
        if not dentro_de(pasta, pastas_do_painel(ctx)):
            raise HTTPException(403, "O painel só abre pastas do estúdio.")
        if not pasta.is_dir():  # nunca abre arquivo: no Windows isso poderia executar um .bat
            raise HTTPException(404, "Essa pasta não existe mais. Confira o Estúdio.")
        await run_in_threadpool(ctx.sistema.abrir_pasta, pasta)
        return Ok()

    @r.post("/sinal-de-vida", response_model=Ok)
    def sinal_de_vida():
        ciclo.sinal()
        return Ok()

    @r.post("/sistema/fechar", response_model=Ok)
    def fechar_painel(tarefas: BackgroundTasks):
        tarefas.add_task(ciclo.desligar)
        return Ok()

    @r.post("/sistema/reiniciar", response_model=Ok)
    def reiniciar_painel(tarefas: BackgroundTasks):
        """13/11 (pedido do Wedson: "sempre que atualizar, abra de novo sozinho"): depois do Atualizar, o painel fecha e
        abre de novo pelo ABRIR_PAINEL.bat. Nunca com etapa rodando (regra de 12/11: não derrubar nada no meio)."""
        if (rodando := ctx.fila.etapa_rodando()):
            raise HTTPException(409, f"Espere a etapa {rodando} terminar antes de reabrir o painel.")
        if ctx.busca_do_dia is not None and ctx.busca_do_dia.rodando() is not None:  # tarefa 84: ela roda ao lado da fila
            raise HTTPException(409, "Espere a busca do dia terminar antes de reabrir o painel.")
        ctx.fila.pausar()
        from servidor.atualizacao import RAIZ
        ctx.sistema.reabrir_o_painel(getattr(ctx.atualizador, "raiz", None) or RAIZ, os.getpid(), ctx.cfg.porta)
        tarefas.add_task(ciclo.desligar)
        return Ok()

    return r
