"""Vídeos, etapas, fila e eventos ao vivo."""
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field, field_validator, model_validator

from servidor import contexto, derivados, fichas, material, metricas, original, pautas, skill_do_canal, takes
from servidor import revisao_dos_quadros
from servidor.banco import FORMATO_DO_VIDEO
from servidor.estudio import normalizar, novo_video
from servidor.rotas.estudio import ERROS_DE_PASTA, erro_de_pasta
from servidor.etapas import EtapaRecusada, em_modo_historia
from servidor import ficha_de_seo
from servidor.pacote import PostDaNoite
from servidor.perguntas import Perguntas
from servidor.projeto_mapa import saidas_do_video


Visual = Literal["pergaminho", "satelite", "atlas", "atlas2"]  # 12/11: os visuais do mapa, os mesmos do canal (tarefas 53 e 59)
Duracao = Literal[60, 90, 100]                             # 12/11: as durações do Short, as mesmas do canal (tarefa 58)


SECAO_DO_MODELO = "Vídeo modelo (dos vídeos de sucesso do nicho)"  # tarefa 120: a seção do CONTEXTO.md do vídeo


class ModeloDoVideo(BaseModel):
    """Tarefa 120: o vídeo de sucesso que este vídeo modela (dos vídeos de sucesso do nicho, na pesquisa de nichos)."""
    titulo: str = Field(max_length=300)
    link: str = Field(max_length=300)
    views: int | None = None
    canal: str | None = Field(None, max_length=200)


class VideoNovo(BaseModel):
    titulo: str = ""
    modelo: ModeloDoVideo | None = None  # tarefa 120: anotado no CONTEXTO.md do vídeo (vazio: como sempre)
    visual: Visual | None = None    # 12/11: o visual só deste vídeo (vazio: o do canal)
    duracao: Duracao | None = None  # 12/11: a duração só deste vídeo (vazio: a do canal)
    pauta: int | None = None   # o número da pauta do canal (pautas.json): o título e os fatos vêm dela
    comecar: bool = False      # já põe o roteiro na fila (o botão "Criar e começar")
    jeito: Literal["pauta", "material"] = "pauta"  # tarefa 20: "material" é o vídeo feito com as suas gravações
    ficha: str | None = None   # tarefa 40: o id de uma ficha pronta do nicho; o vídeo sai "com o meu material", com ela
    formato: Literal["longo"] | None = None  # tarefa 100, o 3.0: o vídeo longo deitado, em takes (vazio: o do canal)

    @field_validator("titulo")
    @classmethod
    def titulo_ok(cls, v: str) -> str:
        return " ".join(v.split())[:120]

    @model_validator(mode="after")
    def titulo_ou_pauta(self):
        if not self.titulo and self.pauta is None and not self.ficha:
            raise ValueError("Digite o título do vídeo ou escolha uma pauta.")
        if self.ficha:
            self.jeito = "material"
        return self


class Video(BaseModel):
    id: int
    numero: int
    titulo: str
    pasta: str
    jeito: str
    relacao: str | None = None        # tarefa 24: "vertical" (corte vertical filho) ou "gancho" (versão de gancho)
    pai_numero: int | None = None     # o número do vídeo de onde ele saiu
    variante: str | None = None       # o corte ("V01") ou a letra do gancho ("A")
    etapa_atual: str | None = None    # a primeira etapa que ainda não terminou (None: todas feitas)
    estado_atual: str | None = None
    publicado: bool = False           # tem o link do YouTube guardado (aba Métricas)
    narra_antes: bool = False         # tarefa 121: a narração vem antes do quadro-chave (a aba Narração logo depois do Roteiro)
    tema_proprio: str | None = None   # 12/11: o visual escolhido só para este vídeo (None: o do canal)
    duracao_propria: int | None = None  # 12/11: a duração escolhida só para este vídeo (None: a do canal)
    formato_proprio: str | None = None  # tarefa 100: "longo", o vídeo longo deitado do 3.0 (None: o do canal)


class EscolhaDoVideo(BaseModel):
    """12/11, pedido do Wedson: antes de refazer, o visual e a duração só deste vídeo. None volta ao padrão do canal."""
    visual: Visual | None = None
    duracao: Duracao | None = None


class DecisaoDaPauta(BaseModel):
    aprovada: bool


class SkillDoCanal(BaseModel):
    versao: int
    texto: str
    data: str | None
    revisar: bool   # decisão Q36: mais de 30 dias sem vídeo validado desde a versão em uso
    dias: int


class Pauta(BaseModel):
    numero: int
    titulo: str
    original: str | None = None
    views_do_original: str | None = None
    tema: str | None = None
    notas: str | None = None
    a_conferir: list[str]
    aprovada: bool | None = True      # None: esperando a aprovação 2 (as do lote da etapa 5)
    video_id: int | None = None       # o vídeo que já saiu desta pauta
    numero_ocupado_por: str | None = None  # outro vídeo do canal já usa o número desta pauta (o novo sai com o próximo)
    do_dia: str | None = None         # tarefa 84: a data da busca do dia de onde a pauta veio
    vale_ate: str | None = None       # até quando o assunto continua quente
    por_que_agora: str | None = None  # por que ele está quente hoje, com os números da coleta


class Ficha(BaseModel):
    """Tarefa 40: uma ficha pronta na pasta do nicho (uma pasta com pauta.md), que vira vídeo com um clique."""
    id: str                           # o caminho dela dentro do nicho, com "/"
    numero: int | None = None         # o número do começo do nome da pasta ("12 - ..."), para a ordem
    titulo: str
    formato: str | None = None
    quando: str | None = None         # "Quando dá para fazer", como a ficha escreveu
    pede: int                         # quantos arquivos as tabelas da ficha pedem
    tem: int                          # quantos deles já estão na pasta da ficha
    video_id: int | None = None       # o vídeo que já saiu dela (em qualquer canal do nicho)
    video: str | None = None          # "vídeo 01 do Missão Paralela", para a tela dizer onde está


class SkillPronta(BaseModel):
    """Tarefa 40: uma skill pronta na pasta do nicho (uma pasta "skill" com SKILL.md), para o canal que ainda não tem."""
    caminho: str                      # a pasta dela dentro do nicho, com "/"
    titulo: str                       # a primeira linha de título do SKILL.md


class SkillEscolhida(BaseModel):
    caminho: str


class Etapa(BaseModel):
    id: int
    numero: int
    rotulo: str = ""  # como aparece na tela (as do meu material: 6M a 9M)
    chave: str
    nome: str
    estado: str
    aprovacao: bool
    trabalho: str
    disponivel: bool
    confirma_voz: bool = False
    pela_aba: str | None = None  # a etapa começa pela sua decisão nessa aba do vídeo (a 12, na aba Métricas)
    comentario: str | None = None
    mensagem: str | None = None
    pode_manter: bool = False  # tarefa 96: parada com perguntas e com o resultado pronto: dá para manter como está


class PerguntasDaEtapa(Perguntas):
    pode_manter: bool = False  # tarefa 96: o formulário mostra "Manter como está e aprovar"


class VozConfirmada(BaseModel):
    voz: dict[str, str | None]  # id, nome e idioma, como vêm de /api/vozes


class ParteDaNarracao(BaseModel):
    cena: str
    texto: str
    fala: str = ""                  # o que a voz lê (números por extenso); a legenda é o "texto"
    pronta: bool
    duracao: float | None = None
    conferida: bool | None = None   # passou na conferência automática (None: ainda não conferida)
    nota: int | None = None
    motivos: list[str] = []
    transcrito: str | None = None
    versao: int = 0  # quando o áudio foi gravado: vai no endereço do player, e a parte refeita toca o áudio novo


class Narracao(BaseModel):
    partes: list[ParteDaNarracao]


class NovaFala(BaseModel):
    fala: str


class FalaTrocada(BaseModel):
    item: int
    roteiro: bool                   # o trecho foi achado e trocado no roteiro.md
    avisos: list[str] = []          # desenho que entrava na palavra trocada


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
    video_id: int | None   # None: pergunta numa etapa do canal
    video: str
    canal_id: int   # para a barra abrir o vídeo com um clique
    canal: str
    perfil_id: int


class ItemDaFila(BaseModel):
    id: int
    estado: str
    etapa_id: int
    etapa: str
    numero: int
    trabalho: str
    video_id: int | None        # None: etapa do canal (3 a 5)
    video: str                  # o título do vídeo, ou o nome do canal na etapa do canal
    canal_id: int
    canal: str
    perfil: str
    criado_em: str
    terminado_em: str | None = None
    etapa_estado: str          # o estado da etapa agora: o bloco terminado pode ter deixado a etapa esperando
    mensagem: str | None = None  # da etapa: o motivo da falha, até quando espera a conta, o que conferir


class SituacaoDaFila(BaseModel):
    pausada: bool
    itens: list[ItemDaFila]
    so_video: int | None = None  # tarefa 124: o perfil está rodando só este vídeo (os outros esperam o Retomar deles)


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


# o item da fila com o vídeo dele, ou com o canal (etapas 3 a 5): a etapa do canal não tem vídeo
DO_ITEM_COM_O_ALVO = (" FROM item_fila i JOIN etapa e ON e.id = i.etapa_id"
                      " LEFT JOIN video v ON e.alvo_tipo = 'video' AND v.id = e.alvo_id"
                      " JOIN canal c ON c.id = CASE e.alvo_tipo WHEN 'video' THEN v.canal_id WHEN 'canal' THEN e.alvo_id END")


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["videos"])

    def canal_ou_404(canal_id: int) -> dict:
        with ctx.banco.conexao() as con:
            canal = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
        if not canal:
            raise HTTPException(404, "Canal não encontrado.")
        return dict(canal)

    def videos_do_canal(canal_id: int) -> list[dict]:
        with ctx.banco.conexao() as con:
            return [dict(l) for l in con.execute("SELECT v.id, v.numero, v.titulo, v.pasta, v.jeito, v.relacao, v.variante,"
                                                 " v.tema_proprio, v.duracao_propria, v.formato_proprio, p.numero AS pai_numero"
                                                 " FROM video v LEFT JOIN video p ON p.id = v.pai_id WHERE v.canal_id = ?"
                                                 " ORDER BY v.numero", (canal_id,))]

    def video_do_modelo(canal_id: int, link: str) -> dict | None:
        """Tarefa 120: o vídeo do canal que já modela este vídeo de sucesso (o link anotado no CONTEXTO.md dele)."""
        for v in videos_do_canal(canal_id):
            try:
                texto = (Path(v["pasta"]) / contexto.ARQUIVO).read_text(encoding="utf-8")
            except OSError:
                continue
            secao = texto.partition(f"## {SECAO_DO_MODELO}")[2].partition("\n## ")[0]
            if link in secao:
                return v
        return None

    def pauta_do_canal(canal: dict, numero: int) -> dict:
        try:
            return pautas.pauta_livre(Path(canal["pasta"]), numero, {v["id"]: v["pasta"] for v in videos_do_canal(canal["id"])})
        except pautas.PautaNaoAchada:
            raise HTTPException(404, f"O canal não tem a pauta {numero:02d}.") from None
        except pautas.PautaNaoAprovada:
            raise HTTPException(409, f"Aprove a pauta {numero:02d} antes de criar o vídeo dela.") from None
        except pautas.PautaJaFeita as e:
            with ctx.banco.conexao() as con:
                v = con.execute("SELECT numero FROM video WHERE id = ?", (e.video_id,)).fetchone()
            onde = f"o vídeo {v['numero']:02d}" if v else "um vídeo (que foi apagado do painel)"
            raise HTTPException(409, f"A pauta {numero:02d} já virou {onde}. Abra o vídeo na lista do canal.") from None

    def ficha_livre(canal: dict, ficha_id: str) -> tuple[Path, dict]:
        """(a pasta da ficha, o resumo dela), se ela existe no nicho e ainda não virou vídeo."""
        nicho = nicho_do_canal(canal)
        pasta = fichas.pasta_da_ficha(nicho, ficha_id)
        if pasta is None:
            raise HTTPException(404, "Não achei essa ficha na pasta do nicho. Ela mudou de lugar?")
        if (v := feitas_no_nicho(canal, nicho, fichas.achar(nicho)).get(pasta)) is not None:
            raise HTTPException(409, f"Esta ficha já virou o vídeo {v['numero']:02d} do {v['canal']}. Abra o vídeo na lista do canal.")
        return pasta, fichas.resumo(nicho, pasta)

    def conferir_escolha(estilo: str, formato: str, visual: str | None, duracao: int | None, longo: bool = False,
                         jeito: str = "pauta") -> None:
        if visual is not None and estilo != "mapa":
            raise HTTPException(400, "O visual do mapa é só do estilo mapa ilustrado.")
        if estilo == "dinamico":  # tarefa 102: o Material dinâmico é feito com o material (o Short ou o vídeo longo)
            if jeito != "material":
                raise HTTPException(400, "No Material dinâmico, o vídeo é feito com o seu material: use \"Com o meu material\".")
            if duracao is not None:
                raise HTTPException(400, "No Material dinâmico, a duração sai do material.")
            return
        if longo:  # tarefa 100, o 3.0: o vídeo longo deitado, em takes, leva a qualidade do Atlas 2.0
            if estilo != "mapa" or jeito != "pauta":
                raise HTTPException(400, "O vídeo longo em takes é do estilo mapa ilustrado, feito pelo título ou pela pauta.")
            if visual not in (None, "atlas2"):
                raise HTTPException(400, "O vídeo longo deitado sai no visual Atlas 2.0.")
            if duracao is not None:
                raise HTTPException(400, "A duração é do Short; o vídeo longo tem os takes dele.")
            return
        if duracao is not None and formato != "vertical":
            raise HTTPException(400, "A duração do Short é só do vídeo vertical.")

    @r.post("/canais/{canal_id}/videos", response_model=Video, status_code=201)
    def criar_video(canal_id: int, novo: VideoNovo):
        canal = canal_ou_404(canal_id)
        conferir_escolha(canal["estilo"], canal["formato"], novo.visual, novo.duracao, novo.formato == "longo", novo.jeito)
        with pautas.uma_de_cada_vez():  # dois cliques na mesma pauta não viram dois vídeos
            pauta = pauta_do_canal(canal, novo.pauta) if novo.pauta is not None else None
            ficha = ficha_livre(canal, novo.ficha) if novo.ficha else None
            titulo = novo.titulo or (pauta["titulo"] if pauta else ficha[1]["titulo"])
            if novo.modelo and (feito := video_do_modelo(canal_id, novo.modelo.link)):  # tarefa 120: um vídeo por modelo
                raise HTTPException(409, f"Este vídeo de sucesso já virou o vídeo {feito['numero']:02d} do canal "
                                         f"({feito['titulo']}). Abra esse vídeo, ou escolha outro modelo.")
            with ctx.banco.conexao() as con:
                try:
                    video_id, numero, pasta = novo_video(con, canal["id"], Path(canal["pasta"]), titulo, novo.jeito,
                                                         numero_da_pauta=pauta["numero"] if pauta else None)
                except ERROS_DE_PASTA as e:
                    raise erro_de_pasta(e) from e
                # tarefa 121: o vídeo de pauta do Atlas novo é narrado antes do quadro-chave
                narra_antes = novo.jeito == "pauta" and em_modo_historia({
                    "tema_mapa": novo.visual or canal.get("tema_mapa"), "estilo": canal["estilo"],
                    "formato": "longo" if novo.formato == "longo" else canal["formato"], "relacao": None})
                ctx.etapas.criar_do_video(con, video_id, novo.jeito, narra_antes=narra_antes)
                if novo.visual is not None or novo.duracao is not None:  # 12/11: o visual e a duração só deste vídeo
                    con.execute("UPDATE video SET tema_proprio = ?, duracao_propria = ? WHERE id = ?",
                                (novo.visual, novo.duracao, video_id))
                if novo.formato == "longo" and canal["estilo"] == "dinamico":  # tarefa 102: o longo do Material dinâmico
                    con.execute("UPDATE video SET formato_proprio = 'longo' WHERE id = ?", (video_id,))
                elif novo.formato == "longo":  # tarefa 100: o vídeo longo deitado, em takes, no Atlas 2.0
                    con.execute("UPDATE video SET formato_proprio = 'longo', tema_proprio = 'atlas2' WHERE id = ?", (video_id,))
                if novo.jeito == "material":
                    material.criar_pastas(pasta)
                if ficha:  # tarefa 40: o pauta.md e o material da ficha, e de onde ela veio
                    fichas.trazer(ficha[0], pasta)
                    fichas.marcar(pasta, ficha[1]["id"])
                    contexto.anexar(pasta, f"Vídeo criado da ficha {ficha[1]['id']}: o pauta.md diz o que gravar e como "
                                           "montar; o que a ficha já trazia está em material/, e a aba Material mostra o que falta.")
                if pauta:
                    pautas.escrever_no_video(pasta, pauta)
                    contexto.anexar(pasta, f"Vídeo criado da pauta {pauta['numero']:02d} do canal: os fatos e o que "
                                           "conferir antes de gravar estão em pauta.md.")
                if novo.modelo:  # tarefa 120: o vídeo de sucesso que ele modela
                    m = novo.modelo
                    views = ", com " + f"{m.views:,}".replace(",", ".") + " views" if m.views is not None else ""
                    contexto.acrescentar_secao(pasta, SECAO_DO_MODELO, "\n".join([
                        f"- \"{m.titulo}\"{f', do canal {m.canal}' if m.canal else ''}{views}: {m.link}",
                        "- Este vídeo conta o mesmo assunto do jeito deste canal, com os fatos conferidos, sem copiar o "
                        "título nem o roteiro do modelo."]))
            if pauta:  # só depois de o banco gravar: a marca nunca aponta para um vídeo que não existe
                pautas.marcar_video(Path(canal["pasta"]), pauta["numero"], video_id, pasta)
        roteiro = next((e for e in ctx.etapas.do_video(video_id) if e["chave"] == "roteiro"), None) if novo.comecar else None
        if roteiro:  # 14/11: o vídeo de material (o Material dinâmico pela pauta) começa pelo material, que chega antes
            try:
                ctx.etapas.rodar(roteiro["id"])
            except EtapaRecusada:
                pass  # o vídeo já existe: ele abre e o Inspetor mostra por que o roteiro não entrou na fila
        return situacao_do_video({"id": video_id, "numero": numero, "titulo": titulo, "pasta": str(pasta), "jeito": novo.jeito,
                                  "tema_proprio": "atlas2" if novo.formato == "longo" else novo.visual,
                                  "duracao_propria": novo.duracao, "formato_proprio": novo.formato})

    @r.put("/videos/{video_id}/escolha", response_model=Video)
    def escolher(video_id: int, escolha: EscolhaDoVideo):
        """12/11: o visual e a duração só deste vídeo, que valem do próximo roteiro ou quadro-chave em diante (o Refazer);
        o canal e os outros vídeos não mudam."""
        if not (video := ctx.etapas.video(video_id)):
            raise HTTPException(404, "Vídeo não encontrado.")
        conferir_escolha(video["estilo"], video["formato"], escolha.visual, escolha.duracao)
        with ctx.banco.conexao() as con:
            con.execute("UPDATE video SET tema_proprio = ?, duracao_propria = ? WHERE id = ?",
                        (escolha.visual, escolha.duracao, video_id))
        return situacao_do_video(next(v for v in videos_do_canal(video["canal_id"]) if v["id"] == video_id))

    def situacao_do_video(v: dict) -> Video:
        atual = ctx.etapas.atual(v["id"])
        return Video(**v, etapa_atual=atual["nome"] if atual else None, estado_atual=atual["estado"] if atual else None,
                     publicado=bool(metricas.ler_publicacao(Path(v["pasta"])).get("link")),
                     narra_antes=ctx.etapas.narra_antes(v["id"]))

    @r.get("/canais/{canal_id}/videos", response_model=list[Video])
    def listar_videos(canal_id: int):
        return [situacao_do_video(v) for v in videos_do_canal(canal_id)]

    @r.put("/canais/{canal_id}/pautas/{numero}", response_model=Ok)
    def decidir_pauta(canal_id: int, numero: int, decisao: DecisaoDaPauta):
        """A aprovação 2 (tarefa 13), pauta por pauta."""
        try:
            pautas.decidir(Path(canal_ou_404(canal_id)["pasta"]), numero, decisao.aprovada)
        except pautas.PautaNaoAchada:
            raise HTTPException(404, f"O canal não tem a pauta {numero:02d}.") from None
        return Ok()

    @r.get("/canais/{canal_id}/etapas", response_model=list[Etapa])
    def etapas_do_canal(canal_id: int):
        try:
            return ctx.etapas.do_canal(canal_id)
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.get("/canais/{canal_id}/skill", response_model=SkillDoCanal)
    def ver_skill(canal_id: int):
        canal = canal_ou_404(canal_id)
        pasta = Path(canal["pasta"])
        em_uso = skill_do_canal.atual(pasta)
        if not em_uso:
            raise HTTPException(404, "O canal ainda não tem skill: ela nasce na etapa 4 (Dissecar formato).")
        validacoes = [d for v in videos_do_canal(canal_id) if (d := metricas.validado_em(Path(v["pasta"])))]
        revisar, dias = skill_do_canal.revisar(pasta, validacoes)
        feitas = skill_do_canal.historico(pasta)
        return SkillDoCanal(versao=em_uso[0], texto=em_uso[1], data=feitas[-1]["data"] if feitas else None, revisar=revisar, dias=dias)

    def nicho_do_canal(canal: dict) -> Path:
        with ctx.banco.conexao() as con:
            return Path(con.execute("SELECT pasta FROM nicho WHERE id = ?", (canal["nicho_id"],)).fetchone()["pasta"])

    def feitas_no_nicho(canal: dict, nicho: Path, achadas: list[Path]) -> dict[Path, dict]:
        """A ficha -> o vídeo que saiu dela, em qualquer canal do nicho (a mesma ficha não vira dois vídeos)."""
        with ctx.banco.conexao() as con:
            videos = con.execute("SELECT v.id, v.numero, v.pasta, c.nome AS canal FROM video v JOIN canal c ON c.id = v.canal_id"
                                 " WHERE c.nicho_id = ? ORDER BY v.id", (canal["nicho_id"],)).fetchall()
        feitas: dict[Path, dict] = {}
        for v in videos:
            if (de := fichas.origem(Path(v["pasta"]), nicho, achadas)) is not None:
                feitas.setdefault(de, dict(v))
        return feitas

    @r.get("/canais/{canal_id}/skills-prontas", response_model=list[SkillPronta])
    def listar_skills_prontas(canal_id: int):
        """Tarefa 40: para o canal sem skill, as skills prontas que estão na pasta do nicho."""
        canal = canal_ou_404(canal_id)
        if skill_do_canal.atual(Path(canal["pasta"])):
            return []
        nicho = nicho_do_canal(canal)
        return [SkillPronta(caminho=fichas.id_da_ficha(nicho, pasta), titulo=fichas.titulo_da_skill(pasta))
                for pasta in fichas.skills_prontas(nicho)]

    @r.post("/canais/{canal_id}/skill/usar", response_model=Ok)
    def usar_skill_pronta(canal_id: int, escolha: SkillEscolhida):
        """Copia a skill pronta para o canal (a original fica onde está). Só para o canal que ainda não tem skill."""
        canal = canal_ou_404(canal_id)
        nicho = nicho_do_canal(canal)
        pasta = next((p for p in fichas.skills_prontas(nicho) if fichas.id_da_ficha(nicho, p) == escolha.caminho), None)
        if pasta is None:
            raise HTTPException(404, "Não achei essa skill na pasta do nicho.")
        if not fichas.usar_skill(pasta, Path(canal["pasta"])):
            raise HTTPException(409, "O canal já tem skill. Para trocar, peça na Conversa do canal.")
        contexto.anexar(Path(canal["pasta"]), f"Skill do canal trazida de {escolha.caminho} pela tela.")
        return Ok()

    @r.get("/canais/{canal_id}/fichas", response_model=list[Ficha])
    def listar_fichas(canal_id: int):
        """Tarefa 40: as fichas prontas do nicho, como as pautas do canal, com o vídeo que já saiu de cada uma."""
        canal = canal_ou_404(canal_id)
        nicho = nicho_do_canal(canal)
        achadas = fichas.achar(nicho)
        feitas = feitas_no_nicho(canal, nicho, achadas)
        lista = []
        for pasta in achadas:
            v = feitas.get(pasta)
            lista.append(Ficha(**fichas.resumo(nicho, pasta), video_id=v["id"] if v else None,
                               video=f"vídeo {v['numero']:02d} do {v['canal']}" if v else None))
        return lista

    @r.get("/canais/{canal_id}/pautas", response_model=list[Pauta])
    def listar_pautas(canal_id: int):
        canal = canal_ou_404(canal_id)
        videos = videos_do_canal(canal_id)
        pastas, por_numero = {v["id"]: v["pasta"] for v in videos}, {v["numero"]: v["titulo"] for v in videos}
        lista = []
        for p in pautas.ler(Path(canal["pasta"])):
            feito = pautas.video_da_pauta(p, pastas)
            lista.append(Pauta(**{k: p.get(k) for k in ("numero", "titulo", "original", "views_do_original", "tema", "notas", "aprovada",
                                                        "do_dia", "vale_ate", "por_que_agora")},
                               a_conferir=pautas.a_conferir(p), video_id=feito,
                               numero_ocupado_por=None if feito else por_numero.get(p["numero"])))
        return lista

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

    @r.put("/videos/{video_id}/roteiro", response_model=Ok)
    async def escrever_roteiro(video_id: int, request: Request):
        """O roteiro escrito ou corrigido na tela (texto puro no corpo)."""
        corpo = await request.body()
        if len(corpo) > 200_000:
            raise HTTPException(400, "O roteiro passou de 200 mil caracteres.")
        try:
            await run_in_threadpool(ctx.etapas.roteiro_a_mao, video_id, corpo.decode("utf-8", errors="replace"))
        except EtapaRecusada as e:
            raise _recusa(e) from e
        return Ok()

    @r.get("/videos/{video_id}/original", response_class=PlainTextResponse)
    def ler_original(video_id: int):
        """A legenda do vídeo original do canal modelo (tarefa 28), para comparar com o roteiro."""
        with ctx.banco.conexao() as con:
            video = con.execute("SELECT pasta FROM video WHERE id = ?", (video_id,)).fetchone()
        arq = Path(video["pasta"]) / original.ARQUIVO if video else None
        if not arq or not arq.exists():
            raise HTTPException(404, "Este vídeo não tem o original do canal modelo. Ele é buscado quando o roteiro de um "
                                     "vídeo criado de uma pauta roda.")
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

    class QuadroDaRevisao(BaseModel):  # tarefa 122g
        nome: str                      # dentro de quadro-chave/revisao ("quadros/001_S01_001.4s.jpg" ou "folha_01.jpg")
        cena: str | None = None        # sem cena e sem segundo: a folha de um vídeo de antes da tarefa 122
        segundo: float | None = None
        marcado: bool = False          # a conferência acusou algo neste quadro
        problemas: list[str] = []

    class ProblemaDaRevisao(BaseModel):
        cena: str
        de: float
        ate: float
        texto: str

    class RevisaoDosQuadros(BaseModel):
        quadros: list[QuadroDaRevisao]
        folhas: bool = False           # os quadros são as folhas (o vídeo de antes, sem os quadros soltos)
        problemas: list[ProblemaDaRevisao]

    @r.get("/videos/{video_id}/revisao", response_model=RevisaoDosQuadros)
    def ver_revisao(video_id: int):
        """Tarefa 122g: todos os quadros da revisão do desenho, com os problemas de cada um."""
        return RevisaoDosQuadros(**revisao_dos_quadros.ler(pasta_de_quadros(video_id).parent))

    @r.get("/videos/{video_id}/revisao/{nome:path}")
    def ver_quadro_da_revisao(video_id: int, nome: str):
        arq = revisao_dos_quadros.arquivo(pasta_de_quadros(video_id).parent, nome)
        if arq is None:
            raise HTTPException(404, "Quadro não encontrado.")
        return FileResponse(arq)

    def linha_do_video(video_id: int):
        with ctx.banco.conexao() as con:
            video = con.execute(f"SELECT v.pasta, v.jeito, {FORMATO_DO_VIDEO} AS formato FROM video v"
                                " JOIN canal c ON c.id = v.canal_id"
                                " WHERE v.id = ?", (video_id,)).fetchone()
        if not video:
            raise HTTPException(404, "Vídeo não encontrado.")
        return video

    def video_ou_404(video_id: int) -> Path:
        return Path(linha_do_video(video_id)["pasta"])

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
        projeto = json.loads(arq.read_text(encoding="utf-8"))
        cenas = projeto.get("cenas") or [  # o documentário (tarefa 14) narra por seção, com o texto em narracao/
            {"id": s["id"], "texto": (pasta / s["texto"]).read_text(encoding="utf-8").strip() if (pasta / s["texto"]).is_file() else ""}
            for s in projeto.get("secoes", [])]
        for cena in cenas:
            audio = pasta / "audio" / f"{cena['id']}.wav"
            duracao = None
            if audio.exists():
                try:
                    with wave.open(str(audio)) as w:
                        duracao = round(w.getnframes() / w.getframerate(), 2)
                except (wave.Error, EOFError):
                    pass
            c = conferidas.get(cena["id"])
            partes.append(ParteDaNarracao(cena=cena["id"], texto=cena.get("texto", ""), fala=cena.get("fala") or cena.get("texto", ""),
                                          pronta=audio.exists(), duracao=duracao,
                                          conferida=c.conferida if c and audio.exists() else None,
                                          nota=c.nota if c else None, motivos=c.motivos if c else [],
                                          transcrito=c.transcrito if c else None,
                                          versao=audio.stat().st_mtime_ns if audio.exists() else 0))
        return Narracao(partes=partes)

    @r.get("/videos/{video_id}/narracao/{cena}.wav")
    def ouvir_parte(video_id: int, cena: str):
        pasta = video_ou_404(video_id) / "audio"
        arq = pasta / f"{cena}.wav"
        if "/" in cena or "\\" in cena or arq.parent != pasta or not arq.is_file():
            raise HTTPException(404, "Parte da narração não encontrada.")
        # a parte refeita tem o mesmo nome: o navegador não guarda, senão toca o áudio antigo (pedido do Wedson, 10/11)
        return FileResponse(arq, media_type="audio/wav", headers={"Cache-Control": "no-store"})

    class CorrecaoDasCenas(BaseModel):  # tarefa 122i
        cenas: list[str] = Field(min_length=1, max_length=60)
        comentario: str = Field("", max_length=2000)  # o que está errado (opcional: os problemas medidos vão junto)

    @r.post("/videos/{video_id}/quadro-chave/corrigir", response_model=Ok)
    def corrigir_cenas(video_id: int, pedido: CorrecaoDasCenas):
        """Tarefa 122i: o Claude corrige só as cenas escolhidas; o resto do projeto e a fala ficam como estão."""
        try:
            return Ok(item=ctx.etapas.corrigir_cenas(video_id, pedido.cenas, " ".join(pedido.comentario.split())))
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.post("/videos/{video_id}/narracao/{cena}/refazer", response_model=Ok)
    def refazer_parte(video_id: int, cena: str):
        try:
            return Ok(item=ctx.etapas.refazer_parte_da_narracao(video_id, cena))
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.post("/videos/{video_id}/narracao/{cena}/fala", response_model=FalaTrocada)
    def trocar_fala(video_id: int, cena: str, corpo: NovaFala):
        """Troca a frase da parte (fala, legenda e o trecho do roteiro) e narra de novo só ela."""
        try:
            return FalaTrocada(**ctx.etapas.trocar_fala_da_narracao(video_id, cena, corpo.fala))
        except EtapaRecusada as e:
            raise _recusa(e) from e

    @r.get("/videos/{video_id}/video")
    def ver_video(video_id: int, previa: bool = False):
        """O MP4 do vídeo (ou da prévia), com avançar e voltar no player."""
        import json
        from servidor import roteiro_de_edicao
        linha = linha_do_video(video_id)
        pasta = Path(linha["pasta"])
        arq = pasta / "projeto.json"
        if linha["jeito"] == "material":  # o meu material (tarefa 23): o vídeo vem do roteiro de edição
            if not (pasta / roteiro_de_edicao.ARQUIVO).exists():
                raise HTTPException(404, "Este vídeo ainda não foi montado.")
            try:
                final, rapida, _duracao = roteiro_de_edicao.video_final(pasta)
            except roteiro_de_edicao.RoteiroInvalido as e:
                raise HTTPException(409, str(e)) from e
            nome, video = final.name, rapida if previa else final
        elif not arq.exists() and (pasta / takes.PASTA).is_dir():  # tarefa 100e: o vídeo longo, juntado dos takes
            nome = "" if previa else takes.da_juncao(pasta).get("arquivo", "")
            video = pasta / nome
        elif not arq.exists():
            raise HTTPException(404, "Este vídeo ainda não foi montado.")
        else:
            nome = json.loads(arq.read_text(encoding="utf-8")).get("arquivo_saida", "")
            video = pasta / saidas_do_video(nome)[1 if previa else 0]
        if not nome or not video.is_file():
            raise HTTPException(404, "A prévia ainda não está pronta." if previa else "O vídeo final ainda não está pronto.")
        return FileResponse(video, media_type="video/mp4")

    # ------------------------------------------------------------------ tarefa 24: as versões de gancho
    class VersaoDeGancho(BaseModel):
        id: int
        numero: int
        titulo: str
        gancho: str                     # "original", "A", "B" ou "C"
        estado_atual: str | None = None
        etapa_atual: str | None = None
        visualizacoes: int | None = None
        curtidas: int | None = None
        comentarios: int | None = None
        retencao: float | None = None
        ctr: float | None = None
        decisao: str | None = None      # a sua decisão na etapa 12 (validou ou não)

    class VersoesDeGancho(BaseModel):
        pode_criar: bool
        motivo: str | None              # por que não dá agora (vídeo ainda não aprovado, já criadas, é uma versão)
        versoes: list[VersaoDeGancho]   # o original primeiro; o placar compara as versões

    class CriandoAsVersoes(BaseModel):
        mensagem: str

    def video_inteiro(video_id: int) -> dict:
        if not (video := ctx.etapas.video(video_id)):
            raise HTTPException(404, "Vídeo não encontrado.")
        return video

    @r.get("/videos/{video_id}/versoes-de-gancho", response_model=VersoesDeGancho)
    def ver_versoes_de_gancho(video_id: int):
        video = video_inteiro(video_id)
        with ctx.banco.conexao() as con:
            versoes = derivados.versoes_de_gancho(con, video_id)
        linhas = []
        for v in versoes:
            atual, placar = ctx.etapas.atual(v["id"]), metricas.linha_do_placar(v)
            linhas.append(VersaoDeGancho(**{k: placar[k] for k in ("visualizacoes", "curtidas", "comentarios", "retencao", "ctr",
                                                                   "decisao")},
                                         id=v["id"], numero=v["numero"], titulo=v["titulo"], gancho=v["variante"] or "original",
                                         estado_atual=atual["estado"] if atual else None, etapa_atual=atual["nome"] if atual else None))
        motivo = derivados.por_que_nao_da(ctx.etapas, video)
        return VersoesDeGancho(pode_criar=motivo is None, motivo=motivo, versoes=linhas)

    @r.post("/videos/{video_id}/versoes-de-gancho", response_model=CriandoAsVersoes, status_code=202)
    def criar_versoes_de_gancho(video_id: int):
        """Cria as 3 irmãs em segundo plano: a cópia de uma pasta grande não prende a tela. Elas aparecem na lista do canal."""
        if (motivo := derivados.comecar_versoes_de_gancho(ctx.etapas, video_inteiro(video_id))):
            raise HTTPException(409, motivo)
        return CriandoAsVersoes(mensagem="Criando as 3 versões de gancho; elas entram na fila pela etapa 10.")

    # ------------------------------------------------------------------ tarefa 20: o meu material
    class ItemDoMaterial(BaseModel):
        tipo: str
        nome: str
        tamanho: int
        medido: bool                 # a etapa 6M já mediu este arquivo como ele está
        duracao: float | None = None
        largura: int | None = None
        altura: int | None = None
        tem_som: bool | None = None
        fala: bool | None = None     # a transcrição achou fala
        palavras: int | None = None

    class OpcoesDoMaterial(BaseModel):
        cortes_verticais: bool          # a decupagem marca os trechos que viram vídeos verticais filhos (Q41)
        pode_cortes_verticais: bool     # só no Longo: o vídeo vertical já é vertical

    class MaterialDoVideo(BaseModel):
        pasta: str                   # material/, para o "Abrir pasta"
        itens: list[ItemDoMaterial]
        aceita: dict[str, list[str]]  # as extensões de cada campo de arrastar ("outros" aceita tudo)
        opcoes: OpcoesDoMaterial
        compartilhado: bool = False  # tarefa 24: o corte vertical usa o material do vídeo de origem (envie lá)

    class MudancaDasOpcoes(BaseModel):
        cortes_verticais: bool

    class TrechoDaDecupagem(BaseModel):
        id: str
        arquivo: str                 # dentro de material/ ("gravacoes/camera.mp4")
        tipo: str                    # foto, video ou audio
        inicio: float
        fim: float | None
        duracao: float
        motivo: str
        texto: str                   # o que é dito no trecho (da transcrição da 6M)
        apoios: list[str]
        zooms: int

    class CorteDaDecupagem(BaseModel):
        arquivo: str
        inicio: float
        fim: float
        motivo: str

    class VerticalDaDecupagem(BaseModel):
        id: str
        titulo: str
        trechos: list[str]

    class Decupagem(BaseModel):
        formato: str
        total: float
        legenda: str                 # "padrão", "sem legenda" ou o que mudou (pedido pela Conversa, só neste vídeo)
        trechos: list[TrechoDaDecupagem]
        cortes: list[CorteDaDecupagem]
        verticais: list[VerticalDaDecupagem]

    class MaterialEnviado(BaseModel):
        tipo: str
        nome: str                    # o nome com que ficou (nome repetido ganha número)

    TipoDeMaterial = Literal[material.TIPOS]

    def opcoes_do_material(pasta: Path, formato: str) -> OpcoesDoMaterial:
        return OpcoesDoMaterial(**material.opcoes(pasta), pode_cortes_verticais=material.aceita_cortes_verticais(formato))

    def material_ou_erro(video_id: int, video=None) -> Path:
        video = video or linha_do_video(video_id)
        if video["jeito"] != "material":
            raise HTTPException(409, "Este vídeo é de pauta: o material só entra no vídeo criado com \"Com o meu material\".")
        return Path(video["pasta"])

    class PastaDoMaterial(BaseModel):
        pasta: str

    class MaterialDaPasta(BaseModel):  # tarefa 113: o que veio da pasta escolhida
        vieram: list[str]
        ja_estavam: list[str]
        ignorados: list[str]
        na_fila: bool  # a 6M entrou na fila

    @r.post("/videos/{video_id}/material/pasta", response_model=MaterialDaPasta)
    async def material_da_pasta(video_id: int, pedido: PastaDoMaterial):
        """Tarefa 113: escolher uma pasta põe cada arquivo no seu campo (pelas subpastas do padrão da Edilaine ou pela
        extensão), sem copiar (link no mesmo disco), e põe a 6M na fila. Só a pasta escolhida na janela do painel."""
        video = linha_do_video(video_id)
        pasta = material_ou_erro(video_id, video)
        origem = normalizar(Path(pedido.pasta))
        if origem not in ctx.pastas_escolhidas:
            raise HTTPException(403, "Escolha a pasta pelo botão \"Escolher a pasta do material\", que abre a janela de pastas.")
        if not origem.is_dir():
            raise HTTPException(404, f"A pasta {origem} não existe mais.")
        trazido = await run_in_threadpool(material.importar_pasta, pasta, origem)
        na_fila = False
        if trazido["vieram"]:
            contexto.anexar(pasta, f"Material trazido da pasta {origem}: {len(trazido['vieram'])} arquivo(s).")
            seis = next((e for e in ctx.etapas.do_video(video_id) if e["chave"] == "material"), None)
            if seis:
                try:
                    ctx.etapas.rodar(seis["id"])
                    na_fila = True
                except EtapaRecusada:
                    pass  # a 6M já está na fila ou rodando: ela mede o que chegou
        return MaterialDaPasta(**trazido, na_fila=na_fila)

    @r.get("/videos/{video_id}/material", response_model=MaterialDoVideo)
    def ver_material(video_id: int):
        video = linha_do_video(video_id)
        pasta = material_ou_erro(video_id, video)
        return MaterialDoVideo(pasta=str(material.pasta_do_material(pasta)), itens=[ItemDoMaterial(**i) for i in material.listar(pasta)],
                               aceita={tipo: list(material.EXTENSOES.get(tipo, ())) for tipo in material.TIPOS},
                               opcoes=opcoes_do_material(pasta, video["formato"]),
                               compartilhado=material.compartilhado(pasta))

    # ------------------------------------------------------------------ tarefa 40: a lista do que a ficha pede
    class ItemDaFicha(BaseModel):
        tipo: str                    # o campo do material em que ele entra (gravacoes, audios, fotos, musicas, outros)
        nome: str                    # o nome que a ficha pede ("(uma batida curta).mp3" quando vale qualquer um do tipo)
        descricao: str               # o que é, como a ficha escreveu
        qualquer: bool               # vale qualquer arquivo do tipo (a ficha não fixou o nome)
        tem: bool                    # já está no material do vídeo
        na_ficha: bool               # está na pasta da ficha e ainda não veio para o vídeo ("Trazer da ficha")

    class ListaDaFicha(BaseModel):
        origem: str | None = None    # a ficha de onde o vídeo saiu (o caminho dentro do nicho)
        itens: list[ItemDaFicha]     # vazio: o vídeo não tem ficha, e a aba Material fica como era
        falta: int
        na_ficha: int

    class TrazidosDaFicha(BaseModel):
        trazidos: list[str]          # "tipo/nome" do que veio da ficha

    def ficha_do_video(video_id: int) -> tuple[Path, Path, Path | None]:
        """(a pasta do vídeo, a do nicho, a da ficha de onde ele saiu ou None)."""
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT v.pasta, n.pasta AS nicho FROM video v JOIN canal c ON c.id = v.canal_id"
                                " JOIN nicho n ON n.id = c.nicho_id WHERE v.id = ?", (video_id,)).fetchone()
        if not linha:
            raise HTTPException(404, "Vídeo não encontrado.")
        pasta, nicho = Path(linha["pasta"]), Path(linha["nicho"])
        return pasta, nicho, fichas.origem(pasta, nicho)

    @r.get("/videos/{video_id}/ficha", response_model=ListaDaFicha)
    def ver_ficha(video_id: int):
        """O que a ficha do vídeo pede, com o que já está no material e o que ainda está só na ficha."""
        pasta, nicho, ficha = ficha_do_video(video_id)
        itens = fichas.lista_do_video(pasta, ficha)
        origem = fichas.id_da_ficha(nicho, ficha) if ficha else None
        return ListaDaFicha(origem=origem, itens=[ItemDaFicha(**i) for i in itens], falta=sum(not i["tem"] for i in itens),
                            na_ficha=sum(i["na_ficha"] for i in itens))

    @r.post("/videos/{video_id}/ficha/trazer", response_model=TrazidosDaFicha)
    def trazer_da_ficha(video_id: int):
        """O que você gravou ou pôs na ficha depois de criar o vídeo vem para o material dele (nada é sobrescrito)."""
        pasta, _nicho, ficha = ficha_do_video(video_id)
        if ficha is None:
            raise HTTPException(404, "Este vídeo não saiu de uma ficha.")
        return TrazidosDaFicha(trazidos=fichas.trazer(ficha, pasta))

    @r.put("/videos/{video_id}/material/opcoes", response_model=OpcoesDoMaterial)
    def mudar_opcoes_do_material(video_id: int, mudanca: MudancaDasOpcoes):
        video = linha_do_video(video_id)
        pasta = material_ou_erro(video_id, video)
        if material.compartilhado(pasta):
            raise HTTPException(409, "Este corte vertical usa o material do vídeo de origem: as opções ficam lá.")
        if mudanca.cortes_verticais and not material.aceita_cortes_verticais(video["formato"]):
            raise HTTPException(409, "Cortes verticais só saem de um vídeo Longo: este canal já é Vertical.")
        if any(e["chave"] == "decupagem" and e["estado"] in ("na_fila", "rodando") for e in ctx.etapas.do_video(video_id)):
            raise HTTPException(409, "A decupagem está rodando: espere terminar para mudar os cortes verticais.")
        material.gravar_opcoes(pasta, mudanca.cortes_verticais)
        return opcoes_do_material(pasta, video["formato"])

    @r.get("/videos/{video_id}/decupagem", response_model=Decupagem)
    def ver_decupagem(video_id: int):
        """O roteiro de edição da 7M para a tela: cada trecho com o que é dito nele, o que saiu e os cortes verticais."""
        from servidor import roteiro_de_edicao
        pasta = material_ou_erro(video_id)
        if not (pasta / roteiro_de_edicao.ARQUIVO).is_file():
            raise HTTPException(404, "A decupagem ainda não foi feita (etapa 7M).")
        try:
            roteiro = roteiro_de_edicao.validar(pasta)
        except roteiro_de_edicao.RoteiroInvalido as e:
            raise HTTPException(409, str(e)) from e
        trechos = [TrechoDaDecupagem(
            id=t.id, arquivo=t.arquivo, tipo=t.tipo, inicio=t.inicio, fim=t.fim, duracao=t.duracao, motivo=t.motivo,
            texto=" ".join(p["palavra"] for p in roteiro_de_edicao.palavras_do_trecho(pasta, t)),
            apoios=[a.arquivo for a in t.apoio], zooms=len(t.zoom)) for t in roteiro.trechos]
        estilo = roteiro.estilo_da_legenda
        return Decupagem(formato=roteiro.formato, total=round(roteiro.duracao, 2), trechos=trechos,
                         legenda=estilo.descricao() if estilo else "sem legenda",
                         cortes=[CorteDaDecupagem(**c.model_dump()) for c in roteiro.cortes],
                         verticais=[VerticalDaDecupagem(**v.model_dump()) for v in roteiro.verticais])

    @r.put("/videos/{video_id}/material/{tipo}/{nome}", response_model=MaterialEnviado, status_code=201)
    async def enviar_material(video_id: int, tipo: TipoDeMaterial, nome: str, request: Request):
        """O corpo é o arquivo, em streaming (sem formulário): um vídeo de vários GB não passa pela memória."""
        pasta = await run_in_threadpool(material_ou_erro, video_id)
        try:
            gravado = await material.receber(pasta, tipo, nome, request.stream())
        except material.MaterialRecusado as e:
            raise HTTPException(400, str(e)) from e
        return MaterialEnviado(tipo=tipo, nome=gravado.name)

    @r.get("/videos/{video_id}/material/{tipo}/{nome}")
    def ver_arquivo_do_material(video_id: int, tipo: TipoDeMaterial, nome: str):
        pasta = material.pasta_do_material(material_ou_erro(video_id)) / tipo
        arquivo = pasta / Path(nome).name
        if Path(nome).name != nome or not arquivo.is_file():
            raise HTTPException(404, "Esse arquivo não está no material.")
        return FileResponse(arquivo)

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

    class CapaAlternativa(BaseModel):  # tarefa 50
        numero: int
        url: str
        texto: str
        escolhida: bool

    class PacoteDePublicacao(BaseModel):
        titulo: str
        descricao: str
        tags: list[str]
        lembretes: list[str]
        enviar_em: str = "https://www.youtube.com/upload"  # abre o YouTube Studio na página de envio
        titulos_alternativos: list[str] = []  # tarefa 47
        palavras_chave: list[str] = []
        comentario_fixado: str = ""
        capa: str | None = None  # o endereço da capa.jpg, quando ela existe
        capas: list[CapaAlternativa] = []  # tarefa 50: as alternativas, para você escolher
        post: PostDaNoite | None = None  # 13/11: o post das 18h, que chama de volta para o vídeo das 11h
        pilar: str = ""              # 13/11, a ficha de SEO do canal: o pilar do vídeo e a playlist dele
        playlist: str = ""
        video_relacionado: str = ""  # o vídeo do canal para o campo "Vídeo relacionado" do Studio

    @r.get("/videos/{video_id}/capas/{numero}.jpg")
    def ver_capa_alternativa(video_id: int, numero: int):
        from servidor import capa
        arq = video_ou_404(video_id) / capa.ALTERNATIVA.format(n=numero)
        if not arq.is_file():
            raise HTTPException(404, "Essa capa não existe.")
        return FileResponse(arq, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @r.post("/videos/{video_id}/capas/{numero}/escolher", response_model=Ok)
    def escolher_capa(video_id: int, numero: int):
        """A alternativa escolhida vira o capa.jpg da pasta do vídeo."""
        from servidor import capa
        try:
            capa.escolher(video_ou_404(video_id), numero)
        except capa.CapaNaoSaiu as e:
            raise HTTPException(404, "Essa capa não existe.") from e
        return Ok()

    @r.get("/videos/{video_id}/capa.jpg")
    def ver_capa(video_id: int):
        """Tarefa 47: a capa do vídeo (a do pacote, ou a que o motor do documentário fez)."""
        arq = video_ou_404(video_id) / "capa.jpg"
        if not arq.is_file():
            raise HTTPException(404, "Este vídeo ainda não tem capa.")
        return FileResponse(arq, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @r.get("/videos/{video_id}/pacote", response_model=PacoteDePublicacao)
    def ver_pacote(video_id: int):
        from servidor import pacote
        try:
            p = pacote.ler(video_ou_404(video_id))
        except pacote.PacoteInvalido as e:
            raise HTTPException(404, "O pacote de publicação ainda não está pronto.") from e
        from servidor import capa
        pasta = video_ou_404(video_id)
        escolhida = capa.escolhida(pasta)
        capas = [CapaAlternativa(numero=n, url=f"/api/videos/{video_id}/capas/{n}.jpg", texto=c.texto, escolhida=n == escolhida)
                 for n, c in enumerate(p.todas_as_capas(), 1) if (pasta / capa.ALTERNATIVA.format(n=n)).is_file()]
        return PacoteDePublicacao(titulo=p.titulo, descricao=p.descricao, tags=p.tags, lembretes=pacote.lembretes(pasta, p),
                                  titulos_alternativos=p.titulos_alternativos, palavras_chave=p.palavras_chave,
                                  comentario_fixado=p.comentario_fixado, capas=capas, post=p.post, pilar=p.pilar,
                                  playlist=ficha_de_seo.playlist_do_pilar(ficha_de_seo.ler(pasta.parent.parent), p.pilar),
                                  video_relacionado=p.video_relacionado,
                                  capa=f"/api/videos/{video_id}/capa.jpg" if (pasta / "capa.jpg").is_file() else None)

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

    @r.get("/etapas/{etapa_id}/perguntas", response_model=PerguntasDaEtapa)
    def ver_perguntas(etapa_id: int):
        try:
            pendentes = ctx.etapas.perguntas_da_etapa(etapa_id)
        except EtapaRecusada as e:
            raise _recusa(e) from e
        return PerguntasDaEtapa(perguntas=pendentes.perguntas, pode_manter=ctx.etapas.pode_manter(etapa_id))

    @r.post("/etapas/{etapa_id}/manter", response_model=Ok)
    def manter(etapa_id: int):
        """Tarefa 96: a etapa parada com perguntas fica como está e é aprovada, sem rodar de novo."""
        try:
            ctx.etapas.manter(etapa_id)
        except EtapaRecusada as e:
            raise _recusa(e) from e
        return Ok()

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
        """Abre o Claude Code na pasta, na conta livre da vez do perfil, para conversar à vontade. Tarefa 49: ele escreve só
        dentro da pasta em que abriu e não edita o painel nem os dados (o --settings do painel)."""
        from servidor import protecao
        from servidor.contas import SemContaComLogin, SemContaLivre
        try:
            conta = ctx.contas.escolher(perfil_id)
        except (SemContaLivre, SemContaComLogin) as e:
            raise HTTPException(409, e.mensagem) from e
        regras = protecao.gravar_settings_do_terminal(ctx.cfg.pasta_dados)
        await run_in_threadpool(ctx.sistema.abrir_terminal, Path(pasta), conta.pasta if conta else None,
                                ["claude", "--settings", str(regras)])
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
                "SELECT e.id AS etapa_id, e.nome AS etapa, v.id AS video_id, COALESCE(v.titulo, c.nome) AS video, c.id AS canal_id,"
                " c.nome AS canal, n.perfil_id FROM etapa e"
                " LEFT JOIN video v ON e.alvo_tipo = 'video' AND v.id = e.alvo_id"
                " JOIN canal c ON c.id = CASE WHEN e.alvo_tipo = 'video' THEN v.canal_id ELSE e.alvo_id END"
                " JOIN nicho n ON n.id = c.nicho_id"
                " WHERE e.estado = 'esperando_resposta' ORDER BY e.atualizada_em").fetchall()
        return [PerguntaPendente(**dict(l)) for l in linhas if perfil_id is None or l["perfil_id"] == perfil_id]

    # -------------------------------------------------------------- fila
    @r.get("/fila", response_model=SituacaoDaFila)
    def ver_fila(perfil_id: int | None = None):
        with ctx.banco.conexao() as con:
            # o que espera e o que roda, mais a rodada mais nova de cada etapa (a falha antiga sai quando a etapa roda de novo)
            linhas = con.execute(
                "SELECT i.id, i.estado, i.etapa_id, e.nome AS etapa, e.numero, e.chave, v.id AS video_id, COALESCE(v.titulo, c.nome) AS video,"
                " c.id AS canal_id, c.nome AS canal, p.nome AS perfil, i.criado_em, i.terminado_em, e.estado AS etapa_estado,"
                " e.mensagem" + DO_ITEM_COM_O_ALVO +
                " JOIN perfil p ON p.id = i.perfil_id"
                " WHERE i.estado IN ('na_fila', 'rodando') OR (i.estado IN ('concluido', 'falhou')"
                "   AND (i.estado = 'concluido' OR e.estado = 'falhou')"  # a falha sai quando a etapa sai do erro
                "   AND i.id IN (SELECT MAX(id) AS id FROM item_fila GROUP BY etapa_id ORDER BY id DESC LIMIT 400))"
                " ORDER BY i.id").fetchall()
        from servidor.etapas import POR_CHAVE
        itens = [ItemDaFila(**dict(l), trabalho=POR_CHAVE[l["chave"]].trabalho) for l in linhas]
        # tarefa 114: com o perfil, a pausa é a dele (cada perfil pausa e retoma o que é seu)
        return SituacaoDaFila(pausada=ctx.fila.pausada if perfil_id is None else ctx.fila.pausada_do(perfil_id), itens=itens,
                              so_video=None if perfil_id is None else ctx.fila.so_video(perfil_id))

    @r.post("/fila/pausar", response_model=Ok)
    def pausar(perfil_id: int | None = None):
        ctx.fila.pausar(perfil_id)
        return Ok()

    @r.post("/fila/retomar", response_model=Ok)
    def retomar(perfil_id: int | None = None, video_id: int | None = None):
        """Tarefa 124: com o vídeo, roda só ele (o perfil é o do vídeo); sem ele, como antes."""
        if video_id is not None:
            with ctx.banco.conexao() as con:
                linha = con.execute("SELECT n.perfil_id FROM video v JOIN canal c ON c.id = v.canal_id"
                                    " JOIN nicho n ON n.id = c.nicho_id WHERE v.id = ?", (video_id,)).fetchone()
            if not linha:
                raise HTTPException(404, "Vídeo não encontrado.")
            perfil_id = linha["perfil_id"]
        ctx.fila.retomar(perfil_id, video_id)
        return Ok()

    @r.delete("/fila/{item_id}", response_model=Ok)
    def tirar_da_fila(item_id: int):
        try:
            ctx.etapas.remover_da_fila(item_id)
        except EtapaRecusada as e:
            raise _recusa(e) from e
        return Ok()

    @r.post("/fila/{item_id}/acompanhar", response_model=Ok)
    async def acompanhar(item_id: int):
        """Abre um terminal que segue o log do bloco ao vivo (pedido do Wedson: ver a IA trabalhando, como no chat)."""
        with ctx.banco.conexao() as con:
            item = con.execute("SELECT i.log, e.nome AS etapa, COALESCE(v.titulo, c.nome) AS video" + DO_ITEM_COM_O_ALVO +
                               " WHERE i.id = ?", (item_id,)).fetchone()
        if not item:
            raise HTTPException(404, "Item não encontrado na fila.")
        log = Path(item["log"]) if item["log"] else None
        if not log or not log.exists():
            raise HTTPException(409, "Essa etapa ainda não começou: o que ela faz aparece quando rodar.")
        await run_in_threadpool(ctx.sistema.acompanhar, log, f"{item['etapa']} de {item['video']}")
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
