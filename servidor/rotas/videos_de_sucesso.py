"""Tarefa 120: os vídeos de sucesso de um nicho da pesquisa de nichos (os que mais deram certo e os quentes agora)."""
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from servidor import videos_de_sucesso


class VideoDoNicho(BaseModel):
    id: str
    titulo: str
    sugestao: str        # o título sem as hashtags e os emojis: o começo do título do seu vídeo
    canal: str | None
    do_nicho: bool       # é de um dos canais do nicho
    views: int
    publicado_em: str | None
    dias: float
    views_por_dia: int
    link: str


class VideosDoNicho(BaseModel):
    quando: str
    nicho: str
    formato: str
    termos: list[str]
    sucesso: list[VideoDoNicho]   # o último ano, pelas views
    quentes: list[VideoDoNicho]   # os últimos 7 dias, pelas views por dia
    avisos: list[str]
    unidades: int


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["pesquisas"])

    def nicho_da_pesquisa(pesquisa_id: int, indice: int) -> tuple[dict, Path, dict, list[dict]]:
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM pesquisa WHERE id = ?", (pesquisa_id,)).fetchone()
        if not linha:
            raise HTTPException(404, "Pesquisa não encontrada.")
        pasta = Path(linha["pasta"])
        try:
            resultado = json.loads((pasta / "resultado.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            resultado = {}
        nichos = resultado.get("nichos") or []
        if not 0 <= indice < len(nichos):
            raise HTTPException(404, "Esse nicho não está nesta pesquisa.")
        return dict(linha), pasta, nichos[indice], (resultado.get("candidatos") or []) + (resultado.get("promissores") or [])

    @r.get("/pesquisas/{pesquisa_id}/nichos/{indice}/videos", response_model=VideosDoNicho)
    def ver(pesquisa_id: int, indice: int):
        _linha, pasta, _nicho, _canais = nicho_da_pesquisa(pesquisa_id, indice)
        coleta = videos_de_sucesso.ler(pasta, indice)
        if coleta is None:
            raise HTTPException(404, "Os vídeos de sucesso deste nicho ainda não foram buscados.")
        return coleta

    @r.post("/pesquisas/{pesquisa_id}/nichos/{indice}/videos", response_model=VideosDoNicho)
    def buscar(pesquisa_id: int, indice: int):
        """Só no clique: busca no YouTube e guarda na pasta da pesquisa (abrir de novo não gasta a cota)."""
        linha, pasta, nicho, canais = nicho_da_pesquisa(pesquisa_id, indice)
        try:
            coleta = videos_de_sucesso.coletar(ctx.mineradora.conta(linha["perfil_id"]), nicho, canais)
        except videos_de_sucesso.SemChave as e:
            raise HTTPException(409, str(e)) from e
        videos_de_sucesso.guardar(pasta, indice, coleta)
        return coleta

    return r
