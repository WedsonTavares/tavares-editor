"""Tarefa 119: o canal irmão em inglês (na página do canal) e a versão em inglês do vídeo (no vídeo final aprovado)."""
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

from servidor import versao_em_ingles as vi
from servidor.rotas.estudio import ERROS_DE_PASTA, Canal, Voz, _canal, _preenchido, erro_de_pasta


class CanalEmInglesNovo(BaseModel):
    nome: str
    voz: Voz  # a voz do VoiceStudio que narra em inglês

    @field_validator("nome")
    @classmethod
    def nome_ok(cls, v: str) -> str:
        return _preenchido(v, "o nome do canal", 80)


class CanalIrmao(BaseModel):
    canal: Canal | None         # o irmão em inglês deste canal (None: ainda não tem)
    e_o_irmao_de: Canal | None  # este já é o canal em inglês: o brasileiro dele


class CanalCurto(BaseModel):
    id: int
    nome: str


class VideoDaVersao(BaseModel):
    id: int
    numero: int
    titulo: str
    etapa_atual: str | None = None
    estado_atual: str | None = None


class CartaoDaVersao(BaseModel):
    original: str
    ingles: str


class TrechoDaVersao(BaseModel):
    id: str
    original: str       # o que a voz diz no vídeo brasileiro ("" sem fala)
    fala: str           # o que a voz diz em inglês
    em_portugues: str   # o que a frase em inglês diz, em português
    por_que: str        # o que mudou do original e por quê
    cartoes: list[CartaoDaVersao]


class PontoEmAberto(BaseModel):
    trecho: str = ""
    problema: str = ""
    sugestao: str = ""


class VersaoEmIngles(BaseModel):
    e_versao: bool                       # este vídeo é a versão em inglês
    pode_criar: bool                     # o botão "Fazer a versão em inglês"
    motivo: str | None                   # por que não dá agora
    canal_irmao: CanalCurto | None       # o outro canal: o em inglês (no vídeo brasileiro) ou o brasileiro (na versão)
    versao: VideoDaVersao | None         # no vídeo brasileiro: a versão dele
    original: VideoDaVersao | None       # na versão: o vídeo brasileiro
    trechos: list[TrechoDaVersao]        # na versão: o lado a lado
    pontos_em_aberto: list[PontoEmAberto]  # o que o revisor americano não largou


class CriandoAVersao(BaseModel):
    mensagem: str


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["versao-em-ingles"])

    @r.get("/canais/{canal_id}/canal-em-ingles", response_model=CanalIrmao)
    def ver_canal_em_ingles(canal_id: int):
        with ctx.banco.conexao() as con:
            if not con.execute("SELECT 1 FROM canal WHERE id = ?", (canal_id,)).fetchone():
                raise HTTPException(404, "Canal não encontrado.")
            irmao, brasileiro = vi.canal_em_ingles(con, canal_id), vi.canal_brasileiro(con, canal_id)
        return CanalIrmao(canal=_canal(irmao) if irmao else None, e_o_irmao_de=_canal(brasileiro) if brasileiro else None)

    @r.post("/canais/{canal_id}/canal-em-ingles", response_model=Canal, status_code=201)
    def criar_canal_em_ingles(canal_id: int, novo: CanalEmInglesNovo):
        """O irmão no mesmo nicho, com o formato, o estilo e o canal modelo do brasileiro. O brasileiro não muda."""
        with ctx.banco.conexao() as con:
            try:
                novo_id, _numero, _pasta = vi.criar_canal_em_ingles(con, canal_id, novo.nome, novo.voz.model_dump())
            except vi.CanalRecusado as e:
                raise HTTPException(e.status, e.mensagem) from e
            except ERROS_DE_PASTA as e:
                raise erro_de_pasta(e) from e
            ctx.etapas.criar_do_canal(con, novo_id)
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (novo_id,)).fetchone()
        return _canal(linha)

    def video_ou_404(video_id: int) -> dict:
        if not (video := ctx.etapas.video(video_id)):
            raise HTTPException(404, "Vídeo não encontrado.")
        return video

    def da_versao(linha: dict | None) -> VideoDaVersao | None:
        if not linha:
            return None
        atual = ctx.etapas.atual(linha["id"])
        return VideoDaVersao(id=linha["id"], numero=linha["numero"], titulo=linha["titulo"],
                             etapa_atual=atual["nome"] if atual else None, estado_atual=atual["estado"] if atual else None)

    @r.get("/videos/{video_id}/versao-em-ingles", response_model=VersaoEmIngles)
    def ver_versao_em_ingles(video_id: int):
        video = video_ou_404(video_id)
        e_versao = vi.e_versao(video)
        with ctx.banco.conexao() as con:
            if e_versao:
                outro = vi.canal_brasileiro(con, video["canal_id"])
                pai = con.execute("SELECT id, numero, titulo FROM video WHERE id = ?", (video["pai_id"],)).fetchone()
                versao, original = None, dict(pai) if pai else None
            else:
                outro = vi.canal_em_ingles(con, video["canal_id"])
                versao, original = vi.versao_do_video(con, video_id), None
        motivo = "Esta já é a versão em inglês." if e_versao else vi.por_que_nao_da(ctx.etapas, video)
        trechos, pontos = vi.para_a_tela(Path(video["pasta"])) if e_versao else ([], [])
        return VersaoEmIngles(
            e_versao=e_versao, pode_criar=motivo is None, motivo=motivo,
            canal_irmao=CanalCurto(id=outro["id"], nome=outro["nome"]) if outro else None,
            versao=da_versao(versao), original=da_versao(original),
            trechos=[TrechoDaVersao(**t) for t in trechos],
            pontos_em_aberto=[PontoEmAberto(**{k: str(p.get(k) or "") for k in ("trecho", "problema", "sugestao")}) for p in pontos])

    @r.post("/videos/{video_id}/versao-em-ingles", response_model=CriandoAVersao, status_code=202)
    def criar_versao_em_ingles(video_id: int):
        """Cria a versão no canal irmão em segundo plano; a adaptação (7M) entra na fila."""
        if (motivo := vi.comecar(ctx.etapas, video_ou_404(video_id))):
            raise HTTPException(409, motivo)
        return CriandoAVersao(mensagem="Criando a versão em inglês no canal irmão; a adaptação (7M) entra na fila.")

    return r
