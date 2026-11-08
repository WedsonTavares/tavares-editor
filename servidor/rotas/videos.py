"""Vídeos, etapas, fila e eventos ao vivo."""
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, field_validator

from servidor import contexto
from servidor.estudio import criar_com_manifesto, pasta_numerada_livre, uma_criacao_por_vez
from servidor.rotas.estudio import ERROS_DE_PASTA, erro_de_pasta
from servidor.etapas import EtapaRecusada
from servidor.perguntas import Perguntas
from servidor.projeto_mapa import saidas_do_video


class VideoNovo(BaseModel):
    titulo: str
    jeito: Literal["pauta"] = "pauta"  # "material" chega na tarefa 20

    @field_validator("titulo")
    @classmethod
    def titulo_ok(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Digite o título do vídeo.")
        return v[:120]


class Video(BaseModel):
    id: int
    numero: int
    titulo: str
    pasta: str
    jeito: str


class Etapa(BaseModel):
    id: int
    numero: int
    chave: str
    nome: str
    estado: str
    aprovacao: bool
    trabalho: str
    disponivel: bool
    confirma_voz: bool = False
    comentario: str | None = None
    mensagem: str | None = None


class VozConfirmada(BaseModel):
    voz: dict[str, str | None]  # id, nome e idioma, como vêm de /api/vozes


class ParteDaNarracao(BaseModel):
    cena: str
    texto: str
    pronta: bool
    duracao: float | None = None
    conferida: bool | None = None   # passou na conferência automática (None: ainda não conferida)
    nota: int | None = None
    motivos: list[str] = []
    transcrito: str | None = None


class Narracao(BaseModel):
    partes: list[ParteDaNarracao]


class Reprovacao(BaseModel):
    comentario: str

    @field_validator("comentario")
    @classmethod
    def comentario_ok(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Escreva o que mudar: o comentário vai para o Claude refazer na direção certa.")
        return v


class Respostas(BaseModel):
    respostas: dict[str, str] = {}
    aceitar_recomendacoes: bool = False  # o "sim" das rodadas: aceita todas as recomendações


class PerguntaPendente(BaseModel):
    etapa_id: int
    etapa: str
    video_id: int
    video: str
    canal: str
    perfil_id: int


class ItemDaFila(BaseModel):
    id: int
    estado: str
    etapa_id: int
    etapa: str
    numero: int
    trabalho: str
    video_id: int
    video: str
    canal: str
    perfil: str
    criado_em: str


class SituacaoDaFila(BaseModel):
    pausada: bool
    itens: list[ItemDaFila]


class Evento(BaseModel):
    n: int
    tipo: str
    dados: dict


class Eventos(BaseModel):
    eventos: list[Evento]
    ultimo: int


class Ok(BaseModel):
    ok: bool = True
    item: int | None = None


def _recusa(e: EtapaRecusada) -> HTTPException:
    return HTTPException(e.status, e.mensagem)


def novo_video(con, etapas, canal, titulo: str, jeito: str = "pauta", nome_da_pasta: str | None = None) -> Video:
    """Pasta numerada em videos/, manifesto, CONTEXTO.md e as etapas do vídeo. A pasta leva o título (ou um nome curto)."""
    with uma_criacao_por_vez():
        numero, pasta = pasta_numerada_livre(Path(canal["pasta"]) / "videos", nome_da_pasta or titulo)
        cur = con.execute("INSERT INTO video (canal_id, numero, titulo, pasta, jeito) VALUES (?, ?, ?, ?, ?)",
                          (canal["id"], numero, titulo, str(pasta), jeito))
        criar_com_manifesto(pasta, "video.json", {"id": cur.lastrowid, "tipo": "video", "numero": numero,
                                                  "titulo": titulo, "jeito": jeito},
                            depois=lambda p: contexto.criar(p, "vídeo", f"{numero:02d} - {titulo}"))
    etapas.criar_do_video(con, cur.lastrowid)
    return Video(id=cur.lastrowid, numero=numero, titulo=titulo, pasta=str(pasta), jeito=jeito)


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["videos"])

    @r.post("/canais/{canal_id}/videos", response_model=Video, status_code=201)
    def criar_video(canal_id: int, novo: VideoNovo):
        with ctx.banco.conexao() as con:
            canal = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
            if not canal:
                raise HTTPException(404, "Canal não encontrado.")
            try:
                return novo_video(con, ctx.etapas, canal, novo.titulo, novo.jeito)
            except ERROS_DE_PASTA as e:
                raise erro_de_pasta(e) from e

    @r.get("/canais/{canal_id}/videos", response_model=list[Video])
    def listar_videos(canal_id: int):
        with ctx.banco.conexao() as con:
            linhas = con.execute("SELECT id, numero, titulo, pasta, jeito FROM video WHERE canal_id = ? ORDER BY numero",
                                 (canal_id,)).fetchall()
        return [Video(**dict(l)) for l in linhas]

    @r.get("/videos/{video_id}/etapas", response_model=list[Etapa])
    def etapas_do_video(video_id: int):
        return [Etapa(**e) for e in ctx.etapas.do_video(video_id)]

    @r.get("/videos/{video_id}/roteiro", response_class=PlainTextResponse)
    def ler_roteiro(video_id: int):
        with ctx.banco.conexao() as con:
            video = con.execute("SELECT pasta FROM video WHERE id = ?", (video_id,)).fetchone()
        arq = Path(video["pasta"]) / "roteiro.md" if video else None
        if not arq or not arq.exists():
            raise HTTPException(404, "Este vídeo ainda não tem roteiro.")
        return arq.read_text(encoding="utf-8")

    class Quadros(BaseModel):
        quadros: list[str]

    def pasta_de_quadros(video_id: int) -> Path:
        with ctx.banco.conexao() as con:
            video = con.execute("SELECT pasta FROM video WHERE id = ?", (video_id,)).fetchone()
        if not video:
            raise HTTPException(404, "Vídeo não encontrado.")
        return Path(video["pasta"]) / "quadro-chave"

    @r.get("/videos/{video_id}/quadros", response_model=Quadros)
    def listar_quadros(video_id: int):
        pasta = pasta_de_quadros(video_id)
        nomes = sorted(p.name for p in pasta.iterdir() if p.suffix.lower() in (".png", ".jpg")) if pasta.is_dir() else []
        return Quadros(quadros=nomes)

    @r.get("/videos/{video_id}/quadros/{nome}")
    def ver_quadro(video_id: int, nome: str):
        pasta = pasta_de_quadros(video_id)
        arq = pasta / nome
        if "/" in nome or "\\" in nome or arq.suffix.lower() not in (".png", ".jpg") or arq.parent != pasta or not arq.is_file():
            raise HTTPException(404, "Quadro não encontrado.")
        return FileResponse(arq)

    def video_ou_404(video_id: int) -> Path:
        with ctx.banco.conexao() as con:
            video = con.execute("SELECT pasta FROM video WHERE id = ?", (video_id,)).fetchone()
        if not video:
            raise HTTPException(404, "Vídeo não encontrado.")
        return Path(video["pasta"])

    @r.post("/etapas/{etapa_id}/confirmar-voz", response_model=Ok)
    def confirmar_voz(etapa_id: int, pedido: VozConfirmada):
        if not pedido.voz.get("id") or not pedido.voz.get("nome"):
            raise HTTPException(422, "Escolha uma voz da lista.")
        try:
            return Ok(item=ctx.etapas.confirmar_voz(etapa_id, pedido.voz))
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.get("/videos/{video_id}/narracao", response_model=Narracao)
    def ver_narracao(video_id: int):
        import json
        import wave
        pasta = video_ou_404(video_id)
        arq = pasta / "projeto.json"
        if not arq.exists():
            return Narracao(partes=[])
        from servidor import conferencia
        conferidas = conferencia.ler(pasta)
        partes = []
        for cena in json.loads(arq.read_text(encoding="utf-8")).get("cenas", []):
            audio = pasta / "audio" / f"{cena['id']}.wav"
            duracao = None
            if audio.exists():
                try:
                    with wave.open(str(audio)) as w:
                        duracao = round(w.getnframes() / w.getframerate(), 2)
                except (wave.Error, EOFError):
                    pass
            c = conferidas.get(cena["id"])
            partes.append(ParteDaNarracao(cena=cena["id"], texto=cena.get("texto", ""), pronta=audio.exists(), duracao=duracao,
                                          conferida=c.conferida if c and audio.exists() else None,
                                          nota=c.nota if c else None, motivos=c.motivos if c else [],
                                          transcrito=c.transcrito if c else None))
        return Narracao(partes=partes)

    @r.get("/videos/{video_id}/narracao/{cena}.wav")
    def ouvir_parte(video_id: int, cena: str):
        pasta = video_ou_404(video_id) / "audio"
        arq = pasta / f"{cena}.wav"
        if "/" in cena or "\\" in cena or arq.parent != pasta or not arq.is_file():
            raise HTTPException(404, "Parte da narração não encontrada.")
        return FileResponse(arq, media_type="audio/wav")

    @r.post("/videos/{video_id}/narracao/{cena}/refazer", response_model=Ok)
    def refazer_parte(video_id: int, cena: str):
        try:
            return Ok(item=ctx.etapas.refazer_parte_da_narracao(video_id, cena))
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.get("/videos/{video_id}/video")
    def ver_video(video_id: int, previa: bool = False):
        """O MP4 do vídeo (ou da prévia), com avançar e voltar no player."""
        import json
        pasta = video_ou_404(video_id)
        arq = pasta / "projeto.json"
        if not arq.exists():
            raise HTTPException(404, "Este vídeo ainda não foi montado.")
        nome = json.loads(arq.read_text(encoding="utf-8")).get("arquivo_saida", "")
        video = pasta / saidas_do_video(nome)[1 if previa else 0]
        if not nome or not video.is_file():
            raise HTTPException(404, "A prévia ainda não está pronta." if previa else "O vídeo final ainda não está pronto.")
        return FileResponse(video, media_type="video/mp4")

    class ItemDaConferencia(BaseModel):
        nome: str
        ok: bool
        detalhe: str

    class ConferenciaDoVideo(BaseModel):
        ok: bool
        itens: list[ItemDaConferencia]

    @r.get("/videos/{video_id}/conferencia-video", response_model=ConferenciaDoVideo)
    def ver_conferencia_do_video(video_id: int):
        import json
        arq = video_ou_404(video_id) / "conferencia-video.json"
        if not arq.exists():
            raise HTTPException(404, "O vídeo final ainda não foi conferido.")
        return ConferenciaDoVideo(**json.loads(arq.read_text(encoding="utf-8")))

    class PacoteDePublicacao(BaseModel):
        titulo: str
        descricao: str
        tags: list[str]
        lembretes: list[str]
        enviar_em: str = "https://www.youtube.com/upload"  # abre o YouTube Studio na página de envio

    @r.get("/videos/{video_id}/pacote", response_model=PacoteDePublicacao)
    def ver_pacote(video_id: int):
        from servidor import pacote
        try:
            p = pacote.ler(video_ou_404(video_id))
        except pacote.PacoteInvalido as e:
            raise HTTPException(404, "O pacote de publicação ainda não está pronto.") from e
        return PacoteDePublicacao(titulo=p.titulo, descricao=p.descricao, tags=p.tags, lembretes=pacote.LEMBRETES)

    @r.post("/etapas/{etapa_id}/rodar", response_model=Ok)
    def rodar(etapa_id: int):
        try:
            return Ok(item=ctx.etapas.rodar(etapa_id))
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.post("/etapas/{etapa_id}/aprovar", response_model=Ok)
    def aprovar(etapa_id: int):
        try:
            ctx.etapas.aprovar(etapa_id)
        except EtapaRecusada as e:
            raise _recusa(e) from e
        return Ok()

    @r.post("/etapas/{etapa_id}/reprovar", response_model=Ok)
    def reprovar(etapa_id: int, pedido: Reprovacao):
        try:
            ctx.etapas.reprovar(etapa_id, pedido.comentario)
        except EtapaRecusada as e:
            raise _recusa(e) from e
        return Ok()

    @r.post("/etapas/{etapa_id}/refazer", response_model=Ok)
    def refazer(etapa_id: int):
        try:
            return Ok(item=ctx.etapas.refazer(etapa_id))
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.get("/etapas/{etapa_id}/perguntas", response_model=Perguntas)
    def ver_perguntas(etapa_id: int):
        try:
            return ctx.etapas.perguntas_da_etapa(etapa_id)
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.post("/etapas/{etapa_id}/responder", response_model=Ok)
    def responder(etapa_id: int, pedido: Respostas):
        try:
            return Ok(item=ctx.etapas.responder(etapa_id, pedido.respostas, pedido.aceitar_recomendacoes))
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.get("/etapas/{etapa_id}/pedido", response_class=PlainTextResponse)
    def copiar_pedido(etapa_id: int):
        try:
            return ctx.etapas.pedido_da_etapa(etapa_id)
        except EtapaRecusada as e:
            raise _recusa(e) from e

    async def abrir_terminal_em(pasta: str, perfil_id: int) -> Ok:
        """Abre o Claude Code na pasta, na conta livre da vez do perfil, para conversar à vontade."""
        from servidor.contas import SemContaComLogin, SemContaLivre
        try:
            conta = ctx.contas.escolher(perfil_id)
        except (SemContaLivre, SemContaComLogin) as e:
            raise HTTPException(409, e.mensagem) from e
        await run_in_threadpool(ctx.sistema.abrir_terminal, Path(pasta), conta.pasta if conta else None, ["claude"])
        return Ok()

    @r.post("/videos/{video_id}/terminal", response_model=Ok)
    async def abrir_no_terminal(video_id: int):
        with ctx.banco.conexao() as con:
            video = con.execute("SELECT v.pasta, n.perfil_id FROM video v JOIN canal c ON c.id = v.canal_id"
                                " JOIN nicho n ON n.id = c.nicho_id WHERE v.id = ?", (video_id,)).fetchone()
        if not video:
            raise HTTPException(404, "Vídeo não encontrado.")
        return await abrir_terminal_em(video["pasta"], video["perfil_id"])

    @r.post("/canais/{canal_id}/terminal", response_model=Ok)
    async def abrir_canal_no_terminal(canal_id: int):
        with ctx.banco.conexao() as con:
            canal = con.execute("SELECT c.pasta, n.perfil_id FROM canal c JOIN nicho n ON n.id = c.nicho_id WHERE c.id = ?",
                                (canal_id,)).fetchone()
        if not canal:
            raise HTTPException(404, "Canal não encontrado.")
        return await abrir_terminal_em(canal["pasta"], canal["perfil_id"])

    @r.get("/perguntas-pendentes", response_model=list[PerguntaPendente])
    def perguntas_pendentes(perfil_id: int | None = None):
        with ctx.banco.conexao() as con:
            linhas = con.execute(
                "SELECT e.id AS etapa_id, e.nome AS etapa, v.id AS video_id, v.titulo AS video, c.nome AS canal, n.perfil_id"
                " FROM etapa e JOIN video v ON v.id = e.alvo_id AND e.alvo_tipo = 'video'"
                " JOIN canal c ON c.id = v.canal_id JOIN nicho n ON n.id = c.nicho_id"
                " WHERE e.estado = 'esperando_resposta' ORDER BY e.atualizada_em").fetchall()
        return [PerguntaPendente(**dict(l)) for l in linhas if perfil_id is None or l["perfil_id"] == perfil_id]

    # -------------------------------------------------------------- fila
    @r.get("/fila", response_model=SituacaoDaFila)
    def ver_fila():
        with ctx.banco.conexao() as con:
            linhas = con.execute(
                "SELECT i.id, i.estado, i.etapa_id, e.nome AS etapa, e.numero, v.id AS video_id, v.titulo AS video,"
                " c.nome AS canal, p.nome AS perfil, i.criado_em"
                " FROM item_fila i JOIN etapa e ON e.id = i.etapa_id JOIN video v ON v.id = e.alvo_id AND e.alvo_tipo = 'video'"
                " JOIN canal c ON c.id = v.canal_id JOIN perfil p ON p.id = i.perfil_id"
                " WHERE i.estado IN ('na_fila', 'rodando')"
                "    OR i.id IN (SELECT id FROM item_fila WHERE estado IN ('concluido', 'falhou') ORDER BY id DESC LIMIT 20)"
                " ORDER BY i.id").fetchall()
        from servidor.etapas import POR_NUMERO
        itens = [ItemDaFila(**dict(l), trabalho=POR_NUMERO[l["numero"]].trabalho) for l in linhas]
        return SituacaoDaFila(pausada=ctx.fila.pausada, itens=itens)

    @r.post("/fila/pausar", response_model=Ok)
    def pausar():
        ctx.fila.pausar()
        return Ok()

    @r.post("/fila/retomar", response_model=Ok)
    def retomar():
        ctx.fila.retomar()
        return Ok()

    @r.delete("/fila/{item_id}", response_model=Ok)
    def tirar_da_fila(item_id: int):
        try:
            ctx.etapas.remover_da_fila(item_id)
        except EtapaRecusada as e:
            raise _recusa(e) from e
        return Ok()

    @r.get("/fila/{item_id}/log", response_class=PlainTextResponse)
    def ler_log(item_id: int):
        with ctx.banco.conexao() as con:
            item = con.execute("SELECT log FROM item_fila WHERE id = ?", (item_id,)).fetchone()
        if not item:
            raise HTTPException(404, "Item não encontrado na fila.")
        arq = Path(item["log"])
        return arq.read_text(encoding="utf-8") if arq.exists() else ""

    # -------------------------------------------------------------- eventos ao vivo
    @r.get("/eventos", response_model=Eventos)
    async def eventos(depois: int = 0, espera: float = 25.0):
        lista, ultimo = await run_in_threadpool(ctx.eventos.depois_de, depois, max(0.0, min(espera, 25.0)))
        return Eventos(eventos=[Evento(**e) for e in lista], ultimo=ultimo)

    return r
