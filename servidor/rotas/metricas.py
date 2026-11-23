"""Tarefa 11: a chave do YouTube do perfil, os números de cada vídeo, a decisão da etapa 12 e o placar do canal."""
import subprocess
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator

from servidor import limpeza_do_publicado, metricas, skill_do_canal, takes, tempo_de_criacao, uso_da_ia
from servidor.etapas import EtapaRecusada
from servidor.youtube import FORMATO_DA_CHAVE, ContaDoYouTube, ErroDoYouTube, NaoAchado, id_do_video

Decidido = Literal["validou", "nao_validou"]


class ChaveNova(BaseModel):
    chave: str

    @field_validator("chave")
    @classmethod
    def formato(cls, v: str) -> str:
        v = v.strip()
        if not FORMATO_DA_CHAVE.match(v):
            raise ValueError("Isso não parece uma chave da YouTube Data API: ela começa com AIza e tem 39 letras e números.")
        return v


class Cota(BaseModel):
    usado: int
    limite: int
    zera_em: str


class SituacaoDoYouTube(BaseModel):
    tem_chave: bool
    chave: str | None  # só mascarada: início e fim
    cota: Cota


class Publicacao(BaseModel):
    link: str | None = None
    visto: float | None = Field(None, ge=0, le=100)     # Short: "visto x deslizado", a parte que ficou em vez de passar
    engajadas: int | None = Field(None, ge=0)          # views engajadas, as que valem para comparar e monetizar
    retencao: float | None = Field(None, ge=0, le=100)  # porcentagem média assistida, do Studio
    ctr: float | None = Field(None, ge=0, le=100)       # taxa de cliques das impressões, do Studio


class Leitura(BaseModel):
    data: str
    youtube_id: str | None = None  # de qual vídeo do YouTube é a leitura (sem código: anotada à mão)
    visualizacoes: int | None = None
    curtidas: int | None = None
    comentarios: int | None = None
    horas_de_exibicao: float | None = None
    inscritos_ganhos: int | None = None
    fonte: str | None = None


class UsoDaEtapa(BaseModel):  # 12/11: o que o Claude gastou numa etapa do vídeo
    etapa: str
    chamadas: int
    tokens: int
    saida: int
    custo_usd: float  # equivalente pela tabela da API (na assinatura não se paga por token)
    duracao_s: float


class TempoDaEtapa(BaseModel):  # 13/11: o tempo de cada etapa do vídeo (dos logs)
    etapa: str
    duracao_s: int
    rodadas: int


class TempoDeCriacao(BaseModel):  # 13/11, pedido do Wedson: "além do custo e dos tokens, o tempo de criação"
    trabalho_s: int          # a soma das rodadas das etapas (o tempo das máquinas)
    do_comeco_ao_fim_s: int  # da primeira à última linha dos logs (conta as aprovações e as esperas)
    por_etapa: list[TempoDaEtapa]


class UsoDaIA(BaseModel):  # 12/11: pedido do Wedson, "precificar cada vídeo x retorno"
    chamadas: int
    tokens: int
    saida: int
    custo_usd: float
    duracao_s: float
    por_etapa: list[UsoDaEtapa]


class DoStudio(BaseModel):
    data: str
    visto: float | None = None
    engajadas: int | None = None
    retencao: float | None = None
    ctr: float | None = None


class MetricasDoVideo(BaseModel):
    perfil_id: int
    tem_chave: bool  # o perfil já guardou a chave do YouTube
    link: str | None
    youtube_id: str | None
    leituras: list[Leitura]
    visto: float | None
    engajadas: int | None
    retencao: float | None
    ctr: float | None
    do_studio: list[DoStudio]  # cada vez que você digitou os números do Studio, com a data
    decisao: Decidido | None
    porque: str | None
    pode_decidir: bool
    proposta: str | None  # a proposta da skill do canal, esperando a sua aprovação
    uso_da_ia: UsoDaIA | None = None  # 12/11: o que o Claude gastou no vídeo (None: feito antes do registro)
    tempo_de_criacao: TempoDeCriacao | None = None  # 13/11: quanto tempo o vídeo levou (None: sem logs)


class Decisao(BaseModel):
    validou: bool
    porque: str = Field("", max_length=600)


class CanalNoYouTube(BaseModel):
    link: str


class CanalAchado(BaseModel):
    id: str
    titulo: str


class LinhaDoPlacar(BaseModel):
    id: int
    numero: int
    titulo: str
    youtube_id: str | None
    visualizacoes: int | None
    curtidas: int | None
    comentarios: int | None
    lido_em: str | None
    visto: float | None
    engajadas: int | None
    retencao: float | None
    ctr: float | None
    abertura: Literal["pergunta", "afirmação"] | None  # da primeira fala do roteiro
    fim: Literal["pede like", "pergunta", "fecho"] | None  # da última fala do roteiro
    custo_ia: float | None = None  # 12/11: o custo equivalente (US$) do Claude no vídeo
    tempo_s: int | None = None     # 13/11: o tempo de criação (a soma das etapas)
    decisao: Decidido | None


class SoNoYouTube(BaseModel):
    id: str
    titulo: str
    publicado_em: str | None = None


class Placar(BaseModel):
    perfil_id: int
    tem_chave: bool
    canal_youtube: str | None
    testados: int
    meta: list[int]
    regra: str
    monetizacao: str | None  # só nos canais Vertical
    videos: list[LinhaDoPlacar]
    fora_do_painel: list[SoNoYouTube]


class LeituraDoCanal(BaseModel):
    lidos: int
    unidades: int
    fora_do_painel: int
    ligados_agora: list[str]  # ligados pelo título nesta leitura: confira na aba Métricas de cada um
    sem_ligacao: list[str]    # com pacote, mas sem como ligar (título repetido ou não achado): cole o link


class Ok(BaseModel):
    ok: bool = True


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["metricas"])

    def conta(perfil_id: int) -> ContaDoYouTube:
        return ContaDoYouTube.do_perfil(ctx.cfg.pasta_dados, perfil_id, ctx.google)

    def erro(e: Exception) -> HTTPException:
        if isinstance(e, ErroDoYouTube):
            return HTTPException(e.status, str(e))
        return HTTPException(e.status, e.mensagem)  # EtapaRecusada

    def perfil_ou_404(perfil_id: int):
        with ctx.banco.conexao() as con:
            if not con.execute("SELECT 1 FROM perfil WHERE id = ?", (perfil_id,)).fetchone():
                raise HTTPException(404, "Perfil não encontrado.")

    def video_ou_404(video_id: int) -> dict:
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT v.*, n.perfil_id FROM video v JOIN canal c ON c.id = v.canal_id"
                                " JOIN nicho n ON n.id = c.nicho_id WHERE v.id = ?", (video_id,)).fetchone()
        if not linha:
            raise HTTPException(404, "Vídeo não encontrado.")
        return dict(linha)

    def canal_ou_404(canal_id: int) -> dict:
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT c.*, n.perfil_id FROM canal c JOIN nicho n ON n.id = c.nicho_id WHERE c.id = ?",
                                (canal_id,)).fetchone()
        if not linha:
            raise HTTPException(404, "Canal não encontrado.")
        return dict(linha)

    # --- chave do YouTube do perfil -------------------------------------------------------------------------
    def situacao(perfil_id: int) -> SituacaoDoYouTube:
        c = conta(perfil_id)
        return SituacaoDoYouTube(tem_chave=c.chave() is not None, chave=c.mascarada(), cota=Cota(**c.cota()))

    @r.get("/perfis/{perfil_id}/youtube", response_model=SituacaoDoYouTube)
    def ver_chave(perfil_id: int):
        perfil_ou_404(perfil_id)
        return situacao(perfil_id)

    @r.put("/perfis/{perfil_id}/youtube", response_model=SituacaoDoYouTube)
    async def guardar_chave(perfil_id: int, nova: ChaveNova):
        perfil_ou_404(perfil_id)
        try:
            await run_in_threadpool(conta(perfil_id).guardar, nova.chave)
        except ErroDoYouTube as e:
            raise erro(e) from e
        return situacao(perfil_id)

    @r.delete("/perfis/{perfil_id}/youtube", response_model=SituacaoDoYouTube)
    def apagar_chave(perfil_id: int):
        perfil_ou_404(perfil_id)
        conta(perfil_id).apagar()
        return situacao(perfil_id)

    # --- números de um vídeo --------------------------------------------------------------------------------
    @r.get("/videos/{video_id}/metricas", response_model=MetricasDoVideo)
    def ver_metricas(video_id: int):
        video = video_ou_404(video_id)
        pasta = Path(video["pasta"])
        p = metricas.ler_publicacao(pasta)
        proposta = pasta / skill_do_canal.PROPOSTA
        return MetricasDoVideo(perfil_id=video["perfil_id"], tem_chave=conta(video["perfil_id"]).chave() is not None,
                               link=p.get("link"), youtube_id=p.get("youtube_id"), leituras=metricas.leituras(pasta),
                               visto=p.get("visto"), engajadas=p.get("engajadas"),
                               retencao=p.get("retencao"), ctr=p.get("ctr"), do_studio=p.get("do_studio", []),
                               decisao=p.get("decisao"), porque=p.get("porque"), pode_decidir=ctx.etapas.pode_decidir(video_id),
                               proposta=proposta.read_text(encoding="utf-8") if proposta.is_file() else None,
                               uso_da_ia=uso_da_ia.resumo(pasta), tempo_de_criacao=tempo_de_criacao.resumo(pasta))

    def limpar_se_publicado(video: dict, pasta: Path) -> None:
        """Tarefa 123: com o link confirmado pelo YouTube, o resto da pasta do vídeo vai para a Lixeira (uma vez só). Se a
        Lixeira falhar, a leitura segue, e a limpeza tenta de novo na próxima confirmação."""
        if not limpeza_do_publicado.vale_para(video):
            return
        try:
            limpeza_do_publicado.depois_de_publicar(pasta, ctx.sistema.mandar_varios_para_lixeira)
        except (OSError, subprocess.CalledProcessError):
            pass

    @r.put("/videos/{video_id}/publicacao", response_model=Ok)
    def guardar_publicacao(video_id: int, publicacao: Publicacao):
        video = video_ou_404(video_id)
        pasta = Path(video["pasta"])
        campos = publicacao.model_dump(exclude_unset=True)
        if "link" in campos:
            youtube_id = id_do_video(campos["link"] or "")
            if not youtube_id:
                raise HTTPException(400, "Não reconheci esse link do YouTube. Cole o endereço do vídeo, como youtube.com/shorts/...")
            metricas.gravar_publicacao(pasta, link=campos["link"].strip(), youtube_id=youtube_id)
            # tarefa 123: com a chave do YouTube, o link já é conferido e, achado o vídeo, a pasta é limpa (a conferência
            # não vira leitura: as leituras seguem pelo "Ler os números"); sem a chave, ou se o YouTube falhar, a limpeza
            # espera a primeira leitura que der certo
            if limpeza_do_publicado.vale_para(video) and conta(video["perfil_id"]).chave() is not None:
                try:
                    achado = youtube_id in conta(video["perfil_id"]).numeros([youtube_id])
                except ErroDoYouTube:
                    achado = False
                if achado:
                    limpar_se_publicado(video, pasta)
        if set(campos) & set(metricas.DO_STUDIO):
            metricas.gravar_do_studio(pasta, **{c: campos.get(c) for c in metricas.DO_STUDIO})
        return Ok()

    @r.post("/videos/{video_id}/metricas/ler", response_model=Leitura)
    async def ler_video(video_id: int):
        video = video_ou_404(video_id)
        pasta = Path(video["pasta"])
        youtube_id = metricas.ler_publicacao(pasta).get("youtube_id")
        if not youtube_id:
            raise HTTPException(409, "Cole antes o link do vídeo publicado.")
        try:
            numeros = (await run_in_threadpool(conta(video["perfil_id"]).numeros, [youtube_id])).get(youtube_id)
            if numeros is None:
                raise NaoAchado("O YouTube não achou esse vídeo: ele está privado, foi apagado ou o link está errado.")
        except ErroDoYouTube as e:
            raise erro(e) from e
        leitura = metricas.anotar(pasta, youtube_id, numeros)
        await run_in_threadpool(limpar_se_publicado, video, pasta)  # tarefa 123: o YouTube achou o vídeo publicado
        return Leitura(**leitura)

    # --- decisão da etapa 12 --------------------------------------------------------------------------------
    @r.post("/videos/{video_id}/decisao", response_model=Ok)
    def decidir(video_id: int, decisao: Decisao):
        try:
            ctx.etapas.decidir(video_id, decisao.validou, decisao.porque.strip())
        except EtapaRecusada as e:
            raise erro(e) from e
        return Ok()

    @r.post("/videos/{video_id}/proposta/descartar", response_model=Ok)
    def descartar(video_id: int):
        try:
            ctx.etapas.descartar_proposta(video_id)
        except EtapaRecusada as e:
            raise erro(e) from e
        return Ok()

    # --- o canal inteiro de uma vez -------------------------------------------------------------------------
    @r.put("/canais/{canal_id}/youtube", response_model=CanalAchado)
    async def guardar_canal(canal_id: int, pedido: CanalNoYouTube):
        canal = canal_ou_404(canal_id)
        try:
            achado = await run_in_threadpool(conta(canal["perfil_id"]).canal, pedido.link)
        except ErroDoYouTube as e:
            raise erro(e) from e
        with ctx.banco.conexao() as con:
            con.execute("UPDATE canal SET youtube_link = ?, youtube_canal_id = ?, youtube_uploads = ? WHERE id = ?",
                        (pedido.link.strip(), achado["id"], achado["uploads"], canal_id))
        return CanalAchado(id=achado["id"], titulo=achado["titulo"])

    def videos_do_canal(canal_id: int) -> list[dict]:
        with ctx.banco.conexao() as con:
            return [dict(v) for v in con.execute(f"SELECT * FROM video WHERE canal_id = ? AND {takes.SEM_TAKES} ORDER BY numero",
                                                 (canal_id,))]  # tarefa 100e: o take não é publicado

    @r.post("/canais/{canal_id}/metricas/ler", response_model=LeituraDoCanal)
    def ler_canal(canal_id: int):
        canal = canal_ou_404(canal_id)
        if not canal.get("youtube_uploads"):
            raise HTTPException(409, "Informe antes o endereço do canal no YouTube (por exemplo, youtube.com/@seucanal).")
        try:
            return LeituraDoCanal(**metricas.atualizar_canal(conta(canal["perfil_id"]), canal, videos_do_canal(canal_id)))
        except ErroDoYouTube as e:
            raise erro(e) from e

    @r.get("/canais/{canal_id}/placar", response_model=Placar)
    def placar(canal_id: int):
        canal = canal_ou_404(canal_id)
        return Placar(perfil_id=canal["perfil_id"], tem_chave=conta(canal["perfil_id"]).chave() is not None,
                      **metricas.placar(canal, videos_do_canal(canal_id)))

    return r
