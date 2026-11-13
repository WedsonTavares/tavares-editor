"""Tarefa 84: o botão "Busca do dia" do canal (o que está quente agora no nicho, em pautas para aprovar)."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from servidor import busca_do_dia


class UltimaBusca(BaseModel):
    quando: str
    entraram: int = 0
    titulos: list[str] = []      # as pautas do dia que entraram em "Pautas para aprovar"
    repetidas: list[str] = []    # as que o painel tirou por repetir o que o canal já tem
    sem_fonte: list[str] = []    # as que vieram sem fonte
    avisos: list[str] = []
    motivo: str | None = None    # quando nenhum assunto serviu, o porquê do Claude
    erro: str | None = None


class EstadoDaBusca(BaseModel):
    rodando: bool
    andamento: str | None = None
    ultima: UltimaBusca | None = None


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["busca do dia"])

    def estado(canal_id: int) -> EstadoDaBusca:
        try:
            return EstadoDaBusca(**ctx.busca_do_dia.estado(canal_id))
        except busca_do_dia.CanalNaoAchado:
            raise HTTPException(404, "Canal não encontrado.") from None

    @r.get("/canais/{canal_id}/busca-do-dia", response_model=EstadoDaBusca)
    def ver_busca(canal_id: int):
        return estado(canal_id)

    @r.post("/canais/{canal_id}/busca-do-dia", response_model=EstadoDaBusca, status_code=202)
    def buscar(canal_id: int):
        """Começa a busca do dia do canal: só no clique, uma por vez, ao lado da fila."""
        try:
            ctx.busca_do_dia.iniciar(canal_id)
        except busca_do_dia.CanalNaoAchado:
            raise HTTPException(404, "Canal não encontrado.") from None
        except busca_do_dia.SemChaveParaABusca as e:
            raise HTTPException(409, str(e)) from None
        except busca_do_dia.JaRodando:
            raise HTTPException(409, "Já tem uma busca do dia rodando. Espere ela terminar.") from None
        return estado(canal_id)

    return r
