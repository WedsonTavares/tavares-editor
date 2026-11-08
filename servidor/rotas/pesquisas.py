"""Tarefa 12: a pesquisa dos nichos aquecidos, guardada na pasta _pesquisas do estúdio, e a escolha do canal modelo."""
import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from servidor import mineracao
from servidor.estudio import JaENicho, novo_nicho
from servidor.rotas.estudio import ERROS_DE_PASTA, Nicho, erro_de_pasta


class PedidoDePesquisa(BaseModel):
    tema: str = Field("", max_length=300)  # em branco: pesquisa geral
    janela_dias: int = Field(mineracao.JANELA_PADRAO, ge=7, le=60)


class Estimativa(BaseModel):
    unidades: int
    cota_livre: int
    so_ytdlp: bool  # sem chave ou sem cota: só a busca do yt-dlp, sem conferir a data de criação


class VideoDeSucesso(BaseModel):
    titulo: str
    views: int | None
    link: str


class Filtro(BaseModel):
    aprovado: bool | None = None
    motivo: str | None = None
    nicho_sugerido: str | None = None
    nome_brasileiro: str | None = None
    angulo: str | None = None


class Candidato(BaseModel):
    canal_id: str
    nome: str
    link: str
    criado_em: str | None
    inscritos: int | None
    views: int | None
    videos: int | None
    sucessos: int
    formato: Literal["vertical", "longo"]
    termo: str
    top: list[VideoDeSucesso]
    filtro: Filtro | None = None


class Pesquisa(BaseModel):
    id: int
    tema: str
    estado: Literal["rodando", "concluida", "falhou"]
    criada_em: str
    desatualizada: bool
    pasta: str
    mensagem: str | None = None
    andamento: str | None = None
    avisos: list[str] = []
    candidatos: list[Candidato] = []
    promissores: list[Candidato] = []
    descartados: dict[str, int] = {}


class Escolha(BaseModel):
    canal_id: str
    nome_do_nicho: str | None = None  # cria um nicho novo com este nome...
    nicho_id: int | None = None       # ...ou usa um que já existe


class SugestaoDeCanal(BaseModel):
    nome: str
    canal_modelo: str
    formato: Literal["vertical", "longo"]


class Escolhido(BaseModel):
    nicho: Nicho
    canal: SugestaoDeCanal


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["pesquisas"])

    def perfil_ou_404(perfil_id: int):
        with ctx.banco.conexao() as con:
            perfil = con.execute("SELECT * FROM perfil WHERE id = ?", (perfil_id,)).fetchone()
        if not perfil:
            raise HTTPException(404, "Perfil não encontrado.")
        return dict(perfil)

    def ler(linha) -> Pesquisa:
        pasta = Path(linha["pasta"])
        try:
            criada_em = json.loads((pasta / "pedido.json").read_text(encoding="utf-8"))["criada_em"]
        except (OSError, ValueError, KeyError):
            criada_em = linha["criada_em"].replace(" ", "T")
        try:
            resultado = json.loads((pasta / "resultado.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            resultado = {}
        rodando = linha["estado"] == "rodando"
        return Pesquisa(id=linha["id"], tema=linha["tema"], estado=linha["estado"], criada_em=criada_em, pasta=str(pasta),
                        desatualizada=mineracao.desatualizada(criada_em), mensagem=linha["mensagem"],
                        andamento=ctx.mineradora.andamento if rodando else None, avisos=resultado.get("avisos", []),
                        candidatos=resultado.get("candidatos", []), promissores=resultado.get("promissores", []),
                        descartados=resultado.get("descartados", {}))

    def pesquisa_ou_404(pesquisa_id: int):
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM pesquisa WHERE id = ?", (pesquisa_id,)).fetchone()
        if not linha:
            raise HTTPException(404, "Pesquisa não encontrada.")
        return linha

    @r.get("/perfis/{perfil_id}/pesquisas/estimativa", response_model=Estimativa)
    def estimar(perfil_id: int, tema: str = ""):
        perfil_ou_404(perfil_id)
        conta = ctx.mineradora.conta(perfil_id)
        livre = 10_000 - conta.usado()
        unidades = mineracao.estimativa(tema)
        return Estimativa(unidades=unidades, cota_livre=livre, so_ytdlp=conta.chave() is None or unidades > livre)

    @r.post("/perfis/{perfil_id}/pesquisas", response_model=Pesquisa, status_code=202)
    def pesquisar(perfil_id: int, pedido: PedidoDePesquisa):
        perfil = perfil_ou_404(perfil_id)
        try:
            pesquisa_id = ctx.mineradora.iniciar(perfil, pedido.tema.strip(), pedido.janela_dias)
        except RuntimeError as e:
            raise HTTPException(409, "Já tem uma pesquisa rodando. Espere ela terminar.") from e
        return ler(pesquisa_ou_404(pesquisa_id))

    @r.get("/perfis/{perfil_id}/pesquisas", response_model=list[Pesquisa])
    def listar(perfil_id: int):
        perfil_ou_404(perfil_id)
        with ctx.banco.conexao() as con:
            linhas = con.execute("SELECT * FROM pesquisa WHERE perfil_id = ? ORDER BY id DESC", (perfil_id,)).fetchall()
        return [ler(l) for l in linhas]

    @r.get("/pesquisas/{pesquisa_id}", response_model=Pesquisa)
    def ver(pesquisa_id: int):
        return ler(pesquisa_ou_404(pesquisa_id))

    @r.post("/pesquisas/{pesquisa_id}/escolher", response_model=Escolhido, status_code=201)
    def escolher(pesquisa_id: int, escolha: Escolha):
        """O candidato escolhido vira nicho (novo ou um que já existe), com o canal modelo anotado no contexto."""
        p = ler(pesquisa_ou_404(pesquisa_id))
        candidato = next((c for c in p.candidatos + p.promissores if c.canal_id == escolha.canal_id), None)
        if candidato is None:
            raise HTTPException(404, "Esse canal não está nesta pesquisa.")
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM pesquisa WHERE id = ?", (pesquisa_id,)).fetchone()
            perfil = con.execute("SELECT * FROM perfil WHERE id = ?", (linha["perfil_id"],)).fetchone()
            if escolha.nicho_id is not None:
                nicho = con.execute("SELECT * FROM nicho WHERE id = ? AND perfil_id = ?", (escolha.nicho_id, perfil["id"])).fetchone()
                if not nicho:
                    raise HTTPException(404, "Nicho não encontrado.")
                nicho_id, pasta_do_nicho, nome = nicho["id"], Path(nicho["pasta"]), nicho["nome"]
            else:
                nome = " ".join((escolha.nome_do_nicho or (candidato.filtro.nicho_sugerido if candidato.filtro else "") or "").split())
                if not nome:
                    raise HTTPException(422, "Dê um nome para o nicho.")
                try:
                    nicho_id, pasta_do_nicho = novo_nicho(con, perfil["id"], Path(perfil["pasta_estudio"]), nome[:80],
                                                          f"Canal modelo: {candidato.nome} ({candidato.link})")
                except (*ERROS_DE_PASTA, JaENicho) as e:
                    raise erro_de_pasta(e) from e
        mineracao.contexto_do_nicho(pasta_do_nicho, candidato.model_dump(), Path(p.pasta))
        sugerido = (candidato.filtro.nome_brasileiro if candidato.filtro else None) or candidato.nome
        return Escolhido(nicho=Nicho(id=nicho_id, nome=nome, pasta=str(pasta_do_nicho)),
                         canal=SugestaoDeCanal(nome=sugerido, canal_modelo=candidato.link, formato=candidato.formato))

    return r
