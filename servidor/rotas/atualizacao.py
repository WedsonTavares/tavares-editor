"""Botão Atualizar: o que mudou no GitHub e aplicar (só avançando, com o painel parado de trabalhar)."""
from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from servidor.atualizacao import NaoAtualiza


class CommitNovo(BaseModel):
    hash: str
    mensagem: str
    data: str


class NovidadesDoPainel(BaseModel):
    disponivel: bool
    commits: list[CommitNovo]
    mudancas_locais: list[str]
    erro: str | None


class AtualizacaoAplicada(BaseModel):
    commits: int
    reabrir: bool
    dependencias: bool  # a próxima abertura atualiza as bibliotecas do Python
    tela: bool          # a próxima abertura recompila a tela
    guardadas: str | None = None  # tarefa 49: onde ficou a mudança feita neste PC


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["atualizacao"])

    @r.get("/atualizacao", response_model=NovidadesDoPainel)
    async def novidades():
        n = await run_in_threadpool(ctx.atualizador.novidades)
        return NovidadesDoPainel(disponivel=n.disponivel, commits=[CommitNovo(**vars(c)) for c in n.commits],
                                 mudancas_locais=n.mudancas_locais, erro=n.erro)

    @r.post("/atualizacao/aplicar", response_model=AtualizacaoAplicada)
    async def aplicar():
        if (rodando := ctx.fila.etapa_rodando()):
            raise HTTPException(409, f"Espere a etapa {rodando} terminar (ou pause a fila) antes de atualizar.")
        try:
            aplicada = await run_in_threadpool(ctx.atualizador.aplicar)
        except NaoAtualiza as e:
            raise HTTPException(409, e.mensagem) from e
        ctx.fila.pausar()  # o código no disco já é o novo: nada roda até você fechar e abrir o painel
        return AtualizacaoAplicada(**vars(aplicada))

    return r
