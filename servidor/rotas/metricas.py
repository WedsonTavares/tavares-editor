"""Tarefa 11: a chave do YouTube do perfil, os números de cada vídeo, a decisão da etapa 12 e o placar do canal."""
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator

from servidor import metricas, skill_do_canal
from servidor.etapas import EtapaRecusada
from servidor.youtube import FORMATO_DA_CHAVE, ContaDoYouTube, ErroDoYouTube, NaoAchado, id_do_video

FORA_DO_PAINEL = "youtube-fora-do-painel.json"  # na pasta do canal: o que está no YouTube e não veio do painel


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
    retencao: float | None = Field(None, ge=0, le=100)  # porcentagem média assistida, do Studio
    ctr: float | None = Field(None, ge=0, le=100)       # taxa de cliques das impressões, do Studio


class Leitura(BaseModel):
    data: str
    visualizacoes: int | None = None
    curtidas: int | None = None
    comentarios: int | None = None
    horas_de_exibicao: float | None = None
    inscritos_ganhos: int | None = None
    fonte: str | None = None


class MetricasDoVideo(BaseModel):
    perfil_id: int
    tem_chave: bool  # o perfil já guardou a chave do YouTube
    link: str | None
    youtube_id: str | None
    leituras: list[Leitura]
    retencao: float | None
    ctr: float | None
    decisao: str | None
    porque: str | None
    proposta: str | None  # a proposta da skill do canal, esperando a sua aprovação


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
    retencao: float | None
    ctr: float | None
    decisao: str | None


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


class Ok(BaseModel):
    ok: bool = True


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["metricas"])

    def conta(perfil_id: int) -> ContaDoYouTube:
        return ContaDoYouTube(ctx.cfg.pasta_dados / "perfis" / str(perfil_id), ctx.google)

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
                               retencao=p.get("retencao"), ctr=p.get("ctr"), decisao=p.get("decisao"), porque=p.get("porque"),
                               proposta=proposta.read_text(encoding="utf-8") if proposta.is_file() else None)

    @r.put("/videos/{video_id}/publicacao", response_model=Ok)
    def guardar_publicacao(video_id: int, publicacao: Publicacao):
        pasta = Path(video_ou_404(video_id)["pasta"])
        campos = publicacao.model_dump(exclude_unset=True)
        if "link" in campos:
            youtube_id = id_do_video(campos["link"] or "")
            if not youtube_id:
                raise HTTPException(400, "Não reconheci esse link do YouTube. Cole o endereço do vídeo, como youtube.com/shorts/...")
            campos["youtube_id"] = youtube_id
        metricas.gravar_publicacao(pasta, **campos)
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
        return Leitura(**metricas.anotar(pasta, numeros))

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
            return [dict(v) for v in con.execute("SELECT * FROM video WHERE canal_id = ? ORDER BY numero", (canal_id,))]

    @r.post("/canais/{canal_id}/metricas/ler", response_model=LeituraDoCanal)
    def ler_canal(canal_id: int):
        canal = canal_ou_404(canal_id)
        if not canal.get("youtube_uploads"):
            raise HTTPException(409, "Informe antes o endereço do canal no YouTube (por exemplo, youtube.com/@seucanal).")
        c = conta(canal["perfil_id"])
        antes = c.usado()
        try:
            no_youtube = c.envios(canal["youtube_uploads"])
            videos = [{**v, "youtube_id": metricas.ler_publicacao(Path(v["pasta"])).get("youtube_id"),
                       "titulo_publicado": metricas.titulo_publicado(Path(v["pasta"]), v["titulo"])} for v in videos_do_canal(canal_id)]
            ligados = metricas.ligar_pelo_titulo(videos, no_youtube)
            numeros = c.numeros(list(ligados.values())) if ligados else {}
        except ErroDoYouTube as e:
            raise erro(e) from e
        lidos = 0
        for v in videos:
            youtube_id = ligados.get(v["id"])
            if youtube_id and not v["youtube_id"]:  # ligado agora pelo título: daqui em diante vale o código
                metricas.gravar_publicacao(Path(v["pasta"]), link=f"https://youtu.be/{youtube_id}", youtube_id=youtube_id)
            if youtube_id in numeros:
                metricas.anotar(Path(v["pasta"]), numeros[youtube_id])
                lidos += 1
        fora = [y for y in no_youtube if y["id"] not in set(ligados.values())]
        (Path(canal["pasta"]) / FORA_DO_PAINEL).write_text(json.dumps(fora, ensure_ascii=False, indent=2), encoding="utf-8")
        return LeituraDoCanal(lidos=lidos, unidades=c.usado() - antes, fora_do_painel=len(fora))

    @r.get("/canais/{canal_id}/placar", response_model=Placar)
    def placar(canal_id: int):
        canal = canal_ou_404(canal_id)
        linhas = [metricas.linha_do_placar(v) for v in videos_do_canal(canal_id)]
        try:
            fora = json.loads((Path(canal["pasta"]) / FORA_DO_PAINEL).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            fora = []
        return Placar(perfil_id=canal["perfil_id"], tem_chave=conta(canal["perfil_id"]).chave() is not None,
                      canal_youtube=canal.get("youtube_link"),
                      testados=sum(1 for l in linhas if l["visualizacoes"] is not None or l["decisao"]),
                      meta=list(metricas.META), regra=metricas.REGRA,
                      monetizacao=metricas.MONETIZACAO if canal["formato"] == "vertical" else None,
                      videos=linhas, fora_do_painel=fora)

    return r
