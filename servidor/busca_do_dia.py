"""A busca do dia (tarefa 84): o que está quente agora no nicho do canal, para pautas que não esfriam esperando a vez.

Pedido do Wedson em 13/11: "na frente do nome do canal, um botão de pesquisa: ele vai ao YouTube e traz os vídeos mais
quentes, os nichos e as hashtags mais altas do momento (naquele dia, ou até 2 dias antes), numa pesquisa minuciosa,
aprofundada e verificada, que faça sentido com o nicho do canal"; "confira se não é o mesmo vídeo das pautas que já estão
aí"; e "sem mexer no que já está feito".

1. A coleta vai pela YouTube Data API, porque a página do YouTube (o yt-dlp) não filtra mais pela data: conferido em
   13/11, o filtro "hoje" trouxe 5 vídeos, o "esta semana" 1 e o "Shorts desta semana" da etapa 5 nenhum. Ela lê os envios
   do canal modelo e monta os termos: em inglês, as tags que o modelo repete; em português, o nome do nicho e o que o
   autocompletar sugere para ele. Depois busca os mais vistos postados nas últimas 48 horas em cada termo e lê os vídeos
   achados. A velocidade é medida em views por hora desde a postagem, e as hashtags somam as views dos vídeos em que
   aparecem.
2. O Claude (esforço máximo, pelo rodízio de contas) pesquisa os assuntos e escreve até 3 pautas em pautas-do-dia.json.
3. O painel tira a pauta sem fonte e a que repete o que o canal já tem, e junta as outras às pautas para aprovar, sem
   apagar as que já esperavam.

Roda ao lado da fila, uma busca por vez, só no clique.
"""
import collections
import json
import re
import shutil
import threading
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from servidor import pautas, takes
from servidor.claude import ClaudeNaoInstalado, PedidoClaude
from servidor.youtube import ContaDoYouTube, CotaDoDia, CotaDoGoogle, ErroDoYouTube

JANELA_HORAS = 48         # "naquele dia, ou até 2 dias antes"
PAUTAS_DO_DIA = 3         # combinado com o Wedson: ele escolhe uma ou duas
TERMOS_POR_IDIOMA = 3     # buscas da API por idioma (100 unidades cada)
DURACAO_DO_SHORT = 180    # s: no canal vertical, só Shorts
# os mais quentes que vão para o pedido, em duas listas (13/11, na coleta de verdade do Lupa no Mapa as buscas em
# português trouxeram 98 vídeos, e nenhum chegou ao top 40 pela velocidade: o Brasil tem números menores que o mundo)
NO_MUNDO = 30             # lá fora: as buscas em inglês e o canal modelo (o método da Fábrica: modelar o gringo)
NO_BRASIL = 15            # no Brasil: as buscas em português
HASHTAGS_NO_PEDIDO = 15
VALIDADE_PADRAO_DIAS = 2  # a pauta sem "vale_ate" (ou com uma data que não dá para ler) vale até depois de amanhã
PASTA = "busca-do-dia"
ARQUIVO_DA_IA = "pautas-do-dia.json"
ULTIMA = "ultima.json"
ESFORCO = "xhigh"         # "uma pesquisa muito rigorosa"
ETAPA = "busca do dia"    # o nome no uso-da-ia.json
PEDIDO = Path(__file__).resolve().parent / "pedidos" / "busca-do-dia.md"
TAGS_GENERICAS = {"shorts", "short", "viral", "fyp", "foryou", "foryoupage", "trending", "youtube shorts", "youtubeshorts",
                  "subscribe", "shortsfeed", "shorts video", "ytshorts", "shortvideo", "shortsvideo", "viralshorts",
                  "shortviral", "viralvideo", "explore", "youtube"}
_VAZIAS = {"para", "como", "porque", "quando", "onde", "isso", "esse", "essa", "este", "esta", "mais", "menos", "muito",
           "muita", "sobre", "entre", "depois", "antes", "ainda", "pela", "pelo", "pelas", "pelos", "qual", "quais", "quem",
           "tudo", "nada", "seus", "suas", "dele", "dela", "sera", "seria", "foram", "eram", "estao", "pode", "podem",
           "the", "with", "that", "this", "from", "what", "your", "have", "into", "they", "their", "there", "will"}


class SemChaveParaABusca(Exception):
    def __init__(self):
        super().__init__("A busca do dia precisa da chave do YouTube do perfil: a página do YouTube não filtra mais pela data "
                         "de postagem, e a API do YouTube filtra. Cadastre a chave no perfil (o guia mostra como, de graça).")


class JaRodando(Exception):
    pass


class CanalNaoAchado(Exception):
    pass


class FalhaDaBusca(Exception):
    pass


# ----------------------------------------------------------------------------------------------- a coleta
def _data(texto: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(texto.replace("Z", "+00:00")) if texto else None
    except ValueError:
        return None


def _sugestoes(sugestoes, termo: str) -> list[str]:
    try:
        return [s for s in sugestoes.sugerir(termo) if isinstance(s, str)]
    except Exception:  # noqa: BLE001 (sem internet, ou o Google mudou: segue com o nome do nicho)
        return []


def _latino(titulo: str) -> bool:
    """O título escrito no nosso alfabeto (português, inglês, espanhol...). O título em russo ou híndi fica de fora: não
    dá para julgar o assunto nem adaptar pelo título (13/11: vinham no topo da coleta do Lupa no Mapa)."""
    letras = [c for c in titulo if c.isalpha()]
    return not letras or sum(ord(c) < 0x250 for c in letras) / len(letras) >= 0.7


def termos(canal: dict, sugestoes, tags_do_modelo: collections.Counter) -> list[tuple[str, str, str]]:
    """(termo, idioma, região): em português, o nome do nicho e o que o autocompletar sugere para ele; em inglês, as tags
    que o canal modelo repete (as palavras do nicho gringo)."""
    base = " ".join((canal.get("nicho_nome") or canal["nome"]).lower().split())
    pt = []
    for t in [base] + _sugestoes(sugestoes, base):
        t = " ".join(t.lower().split())
        if t and t not in pt:
            pt.append(t)
    en = [t for t, _n in tags_do_modelo.most_common(TERMOS_POR_IDIOMA)]
    return [(t, "pt", "BR") for t in pt[:TERMOS_POR_IDIOMA]] + [(t, "en", "US") for t in en]


def coletar(conta: ContaDoYouTube, canal: dict, sugestoes, agora: datetime | None = None) -> dict:
    """O que está quente nas últimas 48 horas no nicho do canal, com a velocidade de cada vídeo. Sem chave, recusa; sem
    cota no meio, segue com o que já achou e avisa."""
    agora = agora or datetime.now(timezone.utc)
    if not conta.chave():
        raise SemChaveParaABusca()
    desde = agora - timedelta(hours=JANELA_HORAS)
    curto = canal.get("formato") == "vertical"
    avisos: list[str] = []
    detalhes: dict[str, dict] = {}
    do_modelo: set[str] = set()
    repetidas = collections.Counter()
    try:
        modelo = conta.canal(canal["canal_modelo"])
        envios = conta.envios(modelo["uploads"], paginas=1)
        do_modelo = {e["id"] for e in envios}
        detalhes.update(conta.detalhes([e["id"] for e in envios]))
        for d in detalhes.values():
            for t in {" ".join(t.lower().split()) for t in d["tags"]}:
                repetidas[t] += 1
    except (CotaDoDia, CotaDoGoogle):
        raise
    except ErroDoYouTube as e:
        avisos.append(f"Não consegui ler o canal modelo ({e}); a busca seguiu pelos termos do nicho.")
    tags = collections.Counter({t: n for t, n in repetidas.items()
                                if n >= 2 and t not in TAGS_GENERICAS and 0 < len(t.split()) <= 4})
    lista = termos(canal, sugestoes, tags)
    achados: dict[str, tuple[str, str]] = {}  # o vídeo -> (o termo que o achou, o idioma da busca)
    for termo, idioma, regiao in lista:
        try:
            for v in conta.buscar(termo, desde, duracao="short" if curto else None, idioma=idioma, regiao=regiao):
                achados.setdefault(v["id"], (termo, idioma))
        except (CotaDoDia, CotaDoGoogle) as e:
            avisos.append(f"A cota do YouTube acabou no meio da busca ({e}). Segui com o que já tinha achado.")
            break
        except ErroDoYouTube as e:
            avisos.append(f'A busca de "{termo}" falhou ({e}).')
    faltam = [i for i in achados if i not in detalhes]
    if faltam:
        try:
            detalhes.update(conta.detalhes(faltam))
        except ErroDoYouTube as e:
            avisos.append(f"Não consegui ler todos os vídeos achados ({e}).")
    videos = []
    for vid, d in detalhes.items():
        publicado = _data(d.get("publicado_em"))
        if publicado is None:
            continue
        horas = (agora - publicado).total_seconds() / 3600
        if not 0 <= horas <= JANELA_HORAS or (curto and (d.get("duracao_s") or 0) > DURACAO_DO_SHORT):
            continue
        if not _latino(d.get("titulo", "")):
            continue
        termo, idioma = achados.get(vid, (None, None))
        views = d.get("visualizacoes") or 0
        videos.append({"id": vid, "titulo": d.get("titulo", ""), "canal": d.get("canal"), "horas": round(horas, 1),
                       "views": views, "views_por_hora": int(views / max(horas, 1.0)), "curtidas": d.get("curtidas"),
                       "comentarios": d.get("comentarios"), "hashtags": d.get("hashtags") or [],
                       "do_modelo": vid in do_modelo, "termo": "canal modelo" if vid in do_modelo else termo,
                       "origem": "modelo" if vid in do_modelo else ("brasil" if idioma == "pt" else "mundo"),
                       "link": f"https://www.youtube.com/shorts/{vid}" if curto else f"https://www.youtube.com/watch?v={vid}"})
    videos.sort(key=lambda v: v["views_por_hora"], reverse=True)
    pesos, quantos = collections.Counter(), collections.Counter()
    for v in videos:
        for h in v["hashtags"]:
            if h.lstrip("#") not in TAGS_GENERICAS:
                pesos[h] += v["views"]
                quantos[h] += 1
    return {"quando": agora.isoformat(timespec="minutes"), "janela_horas": JANELA_HORAS,
            "termos": [{"termo": t, "idioma": i} for t, i, _r in lista],
            "videos": videos,
            "hashtags": [{"hashtag": h, "views": n, "videos": quantos[h]} for h, n in pesos.most_common(HASHTAGS_NO_PEDIDO)],
            "do_modelo": sorted((v for v in videos if v["do_modelo"]), key=lambda v: v["horas"]),
            "avisos": avisos, "unidades": conta.usado()}


def _mil(n: int | None) -> str:
    if n is None:
        return "?"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} mi".replace(".", ",")
    return f"{n / 1000:.0f} mil" if n >= 1000 else str(n)


def para_o_pedido(coleta: dict) -> str:
    """A coleta em texto, para o pedido do Claude e para você ler (coleta.md)."""
    def limpo(texto):
        return " ".join(str(texto or "").replace("|", "/").split())

    linhas = [f"Coleta de {coleta['quando']} (UTC): os vídeos postados nas últimas {coleta['janela_horas']} horas, do mais "
              "rápido ao mais lento (views por hora desde a postagem).", ""]
    pt = [t["termo"] for t in coleta["termos"] if t["idioma"] == "pt"]
    en = [t["termo"] for t in coleta["termos"] if t["idioma"] == "en"]
    linhas.append(f"Termos buscados: em português, {', '.join(pt) or 'nenhum'}; em inglês (as tags do canal modelo), "
                  f"{', '.join(en) or 'nenhum'}.")
    listas = (("Lá fora (as buscas em inglês e o canal modelo)", [v for v in coleta["videos"] if v["origem"] != "brasil"][:NO_MUNDO]),
              ("No Brasil (as buscas em português; os números daqui são menores que os de fora)",
               [v for v in coleta["videos"] if v["origem"] == "brasil"][:NO_BRASIL]))
    for titulo, lista in listas:
        linhas += ["", f"### {titulo}", ""]
        if not lista:
            linhas.append("Nenhum vídeo nas últimas 48 horas.")
            continue
        linhas += ["| # | views/hora | views | postado há | título | canal | achado por | link |", "|---|---|---|---|---|---|---|---|"]
        for n, v in enumerate(lista, 1):
            linhas.append(f"| {n} | {_mil(v['views_por_hora'])} | {_mil(v['views'])} | {v['horas']:.0f} h | {limpo(v['titulo'])} | "
                          f"{limpo(v['canal'])} | {limpo(v['termo'])} | {v['link']} |")
    if coleta["hashtags"]:
        linhas += ["", "Hashtags dos vídeos achados, pela soma das views: " + ", ".join(
            f"{h['hashtag']} ({_mil(h['views'])} em {h['videos']} vídeo{'s' if h['videos'] > 1 else ''})" for h in coleta["hashtags"])]
    if coleta["do_modelo"]:
        linhas += ["", "O que o canal modelo postou nas últimas 48 horas:"]
        linhas += [f"- {limpo(v['titulo'])}: {_mil(v['views'])} views em {v['horas']:.0f} h ({_mil(v['views_por_hora'])} por hora)"
                   for v in coleta["do_modelo"]]
    else:
        linhas += ["", "O canal modelo não postou nada nas últimas 48 horas."]
    if coleta["avisos"]:
        linhas += ["", "Avisos da coleta:"] + [f"- {a}" for a in coleta["avisos"]]
    return "\n".join(linhas)


# ----------------------------------------------------------------------------------------------- a trava contra repetir
def _palavras(texto: str) -> set[str]:
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", (texto or "").lower()) if not unicodedata.combining(c))
    return {p for p in re.findall(r"[a-z0-9]+", sem_acento) if len(p) >= 4 and p not in _VAZIAS}


def parecida(nova: dict, existentes: list[dict]) -> str | None:
    """O título do que o canal já tem e que parece o mesmo (duas palavras ou mais em comum e metade das palavras iguais),
    ou None. É a última trava, pelo título: quem compara o assunto é o Claude, que recebe a lista com os temas (um tema
    genérico, como "curiosidade do mapa", juntaria pautas diferentes)."""
    a = _palavras(nova.get("titulo") or "")
    for e in existentes:
        b = _palavras(e.get("titulo") or "")
        comuns = a & b
        if len(comuns) >= 2 and len(comuns) / len(a | b) >= 0.5:
            return e.get("titulo")
    return None


def _vale_ate(valor, hoje: str) -> str:
    try:
        data = date.fromisoformat(str(valor)[:10])
    except ValueError:
        data = None
    minimo = date.fromisoformat(hoje)
    return (data if data and data >= minimo else minimo + timedelta(days=VALIDADE_PADRAO_DIAS)).isoformat()


def receber(pasta_canal: Path, ultimo_video: int, videos: list[dict], hoje: str | None = None) -> dict:
    """Confere as pautas que o Claude escreveu e junta as boas ao pautas.json, para a aprovação. Fica de fora a sem fonte
    e a que repete o que o canal já tem (pautas, descartadas, vídeos e as do mesmo lote); entram até 3."""
    hoje = hoje or date.today().isoformat()
    arq = pasta_canal / ARQUIVO_DA_IA
    try:
        bruto = json.loads(arq.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise pautas.PautasInvalidas(f"O Claude não entregou o {ARQUIVO_DA_IA}. Veja o log e rode a busca de novo.") from None
    except ValueError as e:
        raise pautas.PautasInvalidas(f"O {ARQUIVO_DA_IA} não é um JSON válido ({e}). Rode a busca de novo.") from None
    lote = bruto.get("pautas") if isinstance(bruto, dict) else None
    if not isinstance(lote, list):
        raise pautas.PautasInvalidas(f'O {ARQUIVO_DA_IA} precisa da lista "pautas". Rode a busca de novo.')
    existentes = [*pautas.ler(pasta_canal), *pautas.descartadas(pasta_canal), *videos]
    entram, repetidas, sem_fonte = [], [], []
    for p in lote:
        if not (isinstance(p, dict) and isinstance(p.get("titulo"), str) and p["titulo"].strip()):
            continue
        titulo = " ".join(p["titulo"].split())
        fontes = [f.strip() for f in p.get("fontes") or [] if isinstance(f, str) and f.strip().lower().startswith("http")]
        if not fontes:
            sem_fonte.append(titulo)
        elif parecida(p, existentes + entram):
            repetidas.append(titulo)
        elif len(entram) < PAUTAS_DO_DIA:
            entram.append({**p, "titulo": titulo, "fontes": fontes, "vale_ate": _vale_ate(p.get("vale_ate"), hoje)})
    pautas.acrescentar_do_dia(pasta_canal, entram, ultimo_video, hoje)
    motivo = bruto.get("motivo") if isinstance(bruto.get("motivo"), str) else None
    return {"entraram": len(entram), "titulos": [p["titulo"] for p in entram], "repetidas": repetidas,
            "sem_fonte": sem_fonte, "motivo": motivo}


# ----------------------------------------------------------------------------------------------- quem roda
class BuscaDoDia:
    """Uma busca por vez, ao lado da fila (não usa a placa de vídeo), com um executor do Claude só dela."""

    def __init__(self, ctx, claude):
        self.ctx, self.claude = ctx, claude
        self._rodando: int | None = None  # o canal da busca que está rodando
        self._trava = threading.Lock()
        self.andamento: str | None = None

    def rodando(self) -> int | None:
        return self._rodando

    def _canal(self, canal_id: int) -> dict:
        with self.ctx.banco.conexao() as con:
            linha = con.execute(
                "SELECT c.*, n.nome AS nicho_nome, n.perfil_id, p.nome AS perfil_nome FROM canal c JOIN nicho n ON n.id = c.nicho_id"
                " JOIN perfil p ON p.id = n.perfil_id WHERE c.id = ?", (canal_id,)).fetchone()
            if linha is None:
                raise CanalNaoAchado(canal_id)
            videos = [dict(v) for v in con.execute(f"SELECT numero, titulo FROM video WHERE canal_id = ? AND {takes.SEM_TAKES}",
                                                   (canal_id,))]
        return {**dict(linha), "videos": videos}

    def iniciar(self, canal_id: int) -> None:
        canal = self._canal(canal_id)
        conta = ContaDoYouTube.do_perfil(self.ctx.cfg.pasta_dados, canal["perfil_id"], self.ctx.google)
        if not conta.chave():
            raise SemChaveParaABusca()
        with self._trava:
            if self._rodando is not None:
                raise JaRodando(self._rodando)
            self._rodando = canal_id
        self._avisar(canal_id, "Começando a busca do dia...")
        threading.Thread(target=self._rodar, args=(canal, conta), daemon=True, name="busca-do-dia").start()

    def estado(self, canal_id: int) -> dict:
        canal = self._canal(canal_id)
        try:
            ultima = json.loads((Path(canal["pasta"]) / PASTA / ULTIMA).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            ultima = None
        rodando = self._rodando == canal_id
        return {"rodando": rodando, "andamento": self.andamento if rodando else None, "ultima": ultima}

    def _avisar(self, canal_id: int, texto: str, rodando: bool = True) -> None:
        self.andamento = texto
        self.ctx.eventos.publicar("busca_do_dia", {"canal_id": canal_id, "andamento": texto, "rodando": rodando})

    def _pedido(self, canal: dict, coleta: dict) -> str:
        ja_tem = ([f"- pauta {p['numero']:02d}: {p['titulo']}" + (f" (tema: {p['tema']})" if p.get("tema") else "")
                   for p in pautas.ler(Path(canal["pasta"]))]
                  + [f"- {p['titulo']} (descartada)" for p in pautas.descartadas(Path(canal["pasta"]))]
                  + [f"- vídeo {v['numero']:02d}: {v['titulo']}" for v in canal["videos"]])
        hoje = date.today()
        return PEDIDO.read_text(encoding="utf-8").format(
            canal=canal["nome"], nicho=canal["nicho_nome"], formato=canal["formato"], estilo=canal["estilo"],
            canal_modelo=canal["canal_modelo"], hoje=hoje.strftime("%d/%m/%Y"), quantas=PAUTAS_DO_DIA,
            arquivo=ARQUIVO_DA_IA, coleta=para_o_pedido(coleta), ja_tem="\n".join(ja_tem) or "- nada ainda",
            vale_ate=(hoje + timedelta(days=VALIDADE_PADRAO_DIAS)).isoformat()
        ).rstrip("\n") + self.ctx.etapas._regras_da_fabrica() + "\n"

    def _rodar(self, canal: dict, conta: ContaDoYouTube) -> None:
        from servidor.etapas import ETAPA_DO_USO, FERRAMENTAS_DE_TEXTO, EsperandoConta, FalhaDaEtapa
        pasta = Path(canal["pasta"])
        destino = pasta / PASTA / datetime.now().strftime("%Y-%m-%d_%Hh%M")
        ultima = {"quando": datetime.now().isoformat(timespec="minutes"), "entraram": 0, "titulos": [], "repetidas": [],
                  "sem_fonte": [], "avisos": [], "erro": None, "motivo": None}
        uso = ETAPA_DO_USO.set(ETAPA)  # o custo do Claude fica anotado no uso-da-ia.json do canal, como "busca do dia"
        try:
            self._avisar(canal["id"], "Lendo o canal modelo e buscando no YouTube o que foi postado nas últimas 48 horas...")
            coleta = coletar(conta, canal, self.ctx.sugestoes)
            destino.mkdir(parents=True, exist_ok=True)
            (destino / "coleta.json").write_text(json.dumps(coleta, ensure_ascii=False, indent=1), encoding="utf-8")
            (destino / "coleta.md").write_text(f"# Busca do dia: {canal['nome']}\n\n{para_o_pedido(coleta)}\n", encoding="utf-8")
            ultima["avisos"] = list(coleta["avisos"])
            if not coleta["videos"]:
                raise FalhaDaBusca("O YouTube não trouxe nenhum vídeo do nicho postado nas últimas 48 horas. Tente mais tarde.")
            self._avisar(canal["id"], f"{len(coleta['videos'])} vídeos quentes achados. O Claude está pesquisando os assuntos e "
                                      "conferindo os fatos (leva alguns minutos)...")
            (pasta / ARQUIVO_DA_IA).unlink(missing_ok=True)
            r = self.ctx.etapas.rodar_no_rodizio(
                PedidoClaude(pasta=pasta, texto=self._pedido(canal, coleta), ferramentas=FERRAMENTAS_DE_TEXTO, esforco=ESFORCO),
                canal["perfil_id"], lambda _t: None, claude=self.claude)
            if not r.ok:
                raise FalhaDaBusca(r.mensagem or "O Claude terminou com erro.")
            ultima.update(receber(pasta, max((v["numero"] for v in canal["videos"]), default=0), canal["videos"]))
            shutil.move(str(pasta / ARQUIVO_DA_IA), str(destino / ARQUIVO_DA_IA))
        except EsperandoConta:
            ultima["erro"] = "Todas as contas do Claude estão no limite agora. Rode a busca de novo quando uma liberar."
        except (SemChaveParaABusca, ErroDoYouTube, FalhaDaBusca, FalhaDaEtapa, pautas.PautasInvalidas, ClaudeNaoInstalado) as e:
            ultima["erro"] = getattr(e, "mensagem", None) or str(e)
        except Exception as e:  # noqa: BLE001 (a busca não pode ficar "rodando" para sempre)
            ultima["erro"] = f"Erro inesperado: {type(e).__name__}: {e}"
        finally:
            ETAPA_DO_USO.reset(uso)
            try:
                (pasta / PASTA).mkdir(parents=True, exist_ok=True)
                (pasta / PASTA / ULTIMA).write_text(json.dumps(ultima, ensure_ascii=False, indent=1), encoding="utf-8")
            except OSError:
                pass
            with self._trava:
                self._rodando = None
            fim = (ultima["erro"] or f"Busca do dia pronta: {ultima['entraram']} pauta{'s' if ultima['entraram'] != 1 else ''} "
                                     "em Pautas para aprovar.")
            self._avisar(canal["id"], fim, rodando=False)

    def parar(self) -> None:
        """Painel fechando: o Claude da busca para agora."""
        self.claude.parar()
