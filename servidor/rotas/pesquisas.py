"""Tarefa 12: a pesquisa dos nichos aquecidos, guardada na pasta _pesquisas do estúdio, e a escolha do canal modelo."""
import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from servidor import mineracao
from servidor.youtube import LIMITE_DO_DIA
from servidor.estudio import JaENicho, novo_nicho
from servidor.rotas.estudio import ERROS_DE_PASTA, Nicho, erro_de_pasta


Idioma = Literal["en", "es", "de", "fr"]


class PedidoDePesquisa(BaseModel):
    tema: str = Field("", max_length=300)  # em branco: pesquisa geral
    janela_dias: int = Field(mineracao.JANELA_PADRAO, ge=7, le=60)
    idiomas: list[Idioma] | None = None    # com tema, padrão inglês e espanhol; sem tema, os quatro

    @field_validator("janela_dias")
    @classmethod
    def no_maximo_15(cls, v: int) -> int:
        """Tarefa 42: no máximo 15 dias. "Pesquisar de novo" uma pesquisa antiga (de 21 dias) vale, com 15."""
        return min(v, mineracao.JANELA_MAXIMA)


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
    conferido: bool = True  # a API conferiu a data de criação (sem a chave, não)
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
    # tarefa 42 (as pesquisas guardadas antes não têm): a velocidade e o calor do canal
    dias: int | None = None                       # desde a criação (com a data conferida pela API)
    views_por_dia: int | None = None
    melhor: int | None = None                     # as views do vídeo mais visto
    calor: Literal["quente", "aquecido"] | None = None


class NichoDaPesquisa(BaseModel):
    """Tarefa 42: os canais aprovados que o Claude juntou num nicho, com os temas que estão dando certo."""
    nome: str
    temas: list[str] = []
    por_que: str | None = None
    angulo: str | None = None
    canais: list[str]                             # os canal_id (quentes e aquecidos) do nicho
    calor: Literal["quente", "aquecido"]
    novos: int                                    # quantos canais novos
    views_por_dia: int                            # somadas


class Pesquisa(BaseModel):
    id: int
    nicho_id: int | None = None  # a pesquisa de um nicho; vazio: a pesquisa geral
    tema: str
    janela_dias: int = mineracao.JANELA_PADRAO
    estado: Literal["rodando", "concluida", "falhou"]
    criada_em: str
    desatualizada: bool
    pasta: str
    mensagem: str | None = None
    andamento: str | None = None
    avisos: list[str] = []
    candidatos: list[Candidato] = []            # os quentes (o nome fica: as pesquisas guardadas usam)
    promissores: list[Candidato] = []           # os aquecidos
    descartados: dict[str, int] = {}
    nichos: list[NichoDaPesquisa] = []


class Escolha(BaseModel):
    canal_id: str
    nome_do_nicho: str | None = None  # cria um nicho novo com este nome...
    nicho_id: int | None = None       # ...ou usa um que já existe (padrão: o nicho da pesquisa)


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
            pedido = json.loads((pasta / "pedido.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pedido = {}
        criada_em = pedido.get("criada_em") or linha["criada_em"].replace(" ", "T")
        try:
            resultado = json.loads((pasta / "resultado.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            resultado = {}
        rodando = linha["estado"] == "rodando"
        return Pesquisa(id=linha["id"], nicho_id=linha["nicho_id"], tema=linha["tema"], estado=linha["estado"],
                        janela_dias=pedido.get("janela_dias", mineracao.JANELA_PADRAO), criada_em=criada_em, pasta=str(pasta),
                        desatualizada=mineracao.desatualizada(criada_em), mensagem=linha["mensagem"],
                        andamento=ctx.mineradora.andamento if rodando else None, avisos=resultado.get("avisos", []),
                        candidatos=resultado.get("candidatos", []), promissores=resultado.get("promissores", []),
                        descartados=resultado.get("descartados", {}), nichos=resultado.get("nichos", []))

    def pesquisa_ou_404(pesquisa_id: int):
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM pesquisa WHERE id = ?", (pesquisa_id,)).fetchone()
        if not linha:
            raise HTTPException(404, "Pesquisa não encontrada.")
        return linha

    @r.get("/perfis/{perfil_id}/pesquisas/estimativa", response_model=Estimativa)
    def estimar(perfil_id: int, tema: str = "", idiomas: str = ""):
        perfil_ou_404(perfil_id)
        conta = ctx.mineradora.conta(perfil_id)
        livre = LIMITE_DO_DIA - conta.usado()
        unidades = mineracao.estimativa(tema, [i for i in idiomas.split(",") if i in mineracao.REGIAO] or None)
        return Estimativa(unidades=unidades, cota_livre=livre, so_ytdlp=conta.chave() is None or unidades > livre)

    def comecar(perfil, pedido: PedidoDePesquisa, nicho=None) -> Pesquisa:
        try:
            pesquisa_id = ctx.mineradora.iniciar(perfil, pedido.tema.strip(), pedido.janela_dias, pedido.idiomas, nicho)
        except RuntimeError as e:
            raise HTTPException(409, "Já tem uma pesquisa rodando. Espere ela terminar.") from e
        except ERROS_DE_PASTA as e:
            raise erro_de_pasta(e) from e
        return ler(pesquisa_ou_404(pesquisa_id))

    @r.post("/perfis/{perfil_id}/pesquisas", response_model=Pesquisa, status_code=202)
    def pesquisar(perfil_id: int, pedido: PedidoDePesquisa):
        """A pesquisa geral: fica na pasta _pesquisas do estúdio."""
        return comecar(perfil_ou_404(perfil_id), pedido)

    @r.post("/nichos/{nicho_id}/pesquisas", response_model=Pesquisa, status_code=202)
    def pesquisar_no_nicho(nicho_id: int, pedido: PedidoDePesquisa):
        """A pesquisa de um nicho que já existe: fica na pasta pesquisas do nicho."""
        with ctx.banco.conexao() as con:
            nicho = con.execute("SELECT * FROM nicho WHERE id = ?", (nicho_id,)).fetchone()
        if not nicho:
            raise HTTPException(404, "Nicho não encontrado.")
        return comecar(perfil_ou_404(nicho["perfil_id"]), pedido, dict(nicho))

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
        if p.desatualizada:
            raise HTTPException(409, "Esta pesquisa tem mais de 7 dias, e os números já mudaram. Pesquise de novo antes de escolher.")
        candidato = next((c for c in p.candidatos if c.canal_id == escolha.canal_id), None)
        if candidato is None:
            promissor = next((c for c in p.promissores if c.canal_id == escolha.canal_id), None)
            if promissor:
                velocidade = (f" ({promissor.views_por_dia:,} views por dia)".replace(",", ".")
                              if promissor.views_por_dia is not None else "")
                raise HTTPException(409, f"{promissor.nome} ainda está aquecido{velocidade}, não quente: pela regra da Fábrica, "
                                         "um sucesso isolado pode ser sorte. Ele fica nos aquecidos para você acompanhar.")
            raise HTTPException(404, "Esse canal não está nesta pesquisa.")
        nicho_id_escolhido = escolha.nicho_id if escolha.nicho_id is not None else (None if escolha.nome_do_nicho else p.nicho_id)
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM pesquisa WHERE id = ?", (pesquisa_id,)).fetchone()
            perfil = con.execute("SELECT * FROM perfil WHERE id = ?", (linha["perfil_id"],)).fetchone()
            if nicho_id_escolhido is not None:
                nicho = con.execute("SELECT * FROM nicho WHERE id = ? AND perfil_id = ?", (nicho_id_escolhido, perfil["id"])).fetchone()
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
        mineracao.contexto_do_nicho(pasta_do_nicho, candidato.model_dump(), Path(p.pasta), p.criada_em)
        sugerido = (candidato.filtro.nome_brasileiro if candidato.filtro else None) or candidato.nome
        return Escolhido(nicho=Nicho(id=nicho_id, nome=nome, pasta=str(pasta_do_nicho)),
                         canal=SugestaoDeCanal(nome=sugerido, canal_modelo=candidato.link, formato=candidato.formato))

    return r
