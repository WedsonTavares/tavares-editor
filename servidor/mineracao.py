"""A pesquisa dos nichos quentes e aquecidos (tarefas 12 e 42, decisões Q7, Q17 e Q36; método da Fábrica de Nichos).

Acha canais gringos novos (criados nos últimos 12 dias, ou até 15) que estão crescendo rápido, e junta em nichos:
1. busca: pelo yt-dlp, a busca interna do YouTube por "Shorts desta semana, os mais vistos" em dezenas de temas de várias
   áreas e idiomas (sem cota: é o que dá a visão ampla) e, com a chave, a busca do Google pelos vídeos mais vistos da
   janela nos temas principais (100 unidades cada);
2. confere com a API a data de criação, os inscritos e as views de cada canal e lê os vídeos de cada um;
3. mede a velocidade (views por dia desde a criação): quente com 10 mil por dia ou um vídeo com 100 mil; aquecido com 2
   mil por dia ou um vídeo com 20 mil (pedido do Wedson em 09/11: a onda de GTA 6 que o Claude do Cowork achou, 35 canais
   novos com o melhor Short em 83 mil, não passava na regra antiga de 3 vídeos com 100 mil);
4. o Claude julga pelas regras da Fábrica (tema universal adaptável ao Brasil, sem compilação de terceiros, sem
   personagem com dono, sem rosto ou voz de famosos), sugere o nicho, o nome brasileiro e o ângulo, e junta os canais
   aprovados em nichos, com os temas que estão dando certo.
Sem chave, ou quando a cota acaba (mesmo no meio), segue pelo yt-dlp com o que já achou, sem a data de criação conferida, e
avisa. A pesquisa geral fica na pasta _pesquisas do estúdio; a de um nicho, na pasta pesquisas do nicho. Vence em 7 dias
(ressalva do Wedson na Q36: o que viraliza muda rápido). Roda ao lado da fila, que é só de vídeos e da placa de vídeo.
"""
import json
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from servidor import contexto, estudio
from servidor.claude import ClaudeNaoInstalado, PedidoClaude
from servidor.youtube import CUSTO, LIMITE_DO_DIA, ContaDoYouTube, CotaDoDia, CotaDoGoogle, ErroDoYouTube
from servidor.ytdlp import YtdlpFalhou, entradas, url_da_aba, url_da_busca

JANELA_PADRAO, JANELA_MAXIMA = 12, 15  # pedido do Wedson (09/11): 12 dias, no máximo 15
VIEWS_DE_SUCESSO, SUCESSOS_PARA_VALIDAR = 100_000, 3  # os "vídeos com 100 mil+" que a tela mostra de cada canal
QUENTE_POR_DIA, AQUECIDO_POR_DIA = 10_000, 2_000     # views por dia desde a criação do canal
QUENTE_NO_VIDEO, AQUECIDO_NO_VIDEO = 100_000, 20_000 # ou um vídeo que sozinho já chegou lá
VALIDADE_DIAS = 7
# filtro da busca do YouTube pelo yt-dlp: os vídeos desta semana, os mais vistos primeiro. Conferido em 09/11/2026 com o
# yt-dlp 2026.10.26: o filtro "só Shorts" (o antigo "EgQIBBAJ") passou a devolver a busca vazia
SEMANA_POR_VIEWS = "CAMSAggD"
VIZINHOS = 5                          # a bola de neve: quantos canais quentes ganham uma busca com o título do vídeo que estourou
VIDEOS_POR_BUSCA = 40                 # quantos vídeos o yt-dlp lê de cada busca
FALHAS_SEGUIDAS = 3                   # o yt-dlp que falha tantas vezes seguidas para a busca (está quebrado ou bloqueado)
DURACOES_DA_BUSCA = ("short", None)   # pela API: Shorts (menos de 4 min) e qualquer duração
LEITURAS_ESTIMADAS = 300              # conferir os canais achados (os canais de 50 em 50 e 2 unidades por canal novo)
CANAIS_SEM_CHAVE = 40                 # sem a API, quantos canais o yt-dlp abre (cada um leva uns segundos)
REGIAO = {"en": "US", "es": "MX", "de": "DE", "fr": "FR"}
# pesquisa geral (tarefa 42, "visão ampla e geral"): dezenas de temas de várias áreas, pelo yt-dlp, sem gastar cota
TERMOS_GERAIS = [(t, "en") for t in (
    "history facts", "ancient history", "roman empire", "medieval history", "world war", "military history", "maps",
    "geography facts", "countries compared", "what if", "explained", "science facts", "space facts", "universe",
    "ocean mysteries", "animal facts", "nature facts", "unsolved mysteries", "mythology", "bible stories",
    "psychology facts", "human body facts", "money facts", "economy explained", "business stories", "ai explained",
    "technology facts", "car facts", "engineering", "aviation facts", "survival", "food history", "sports history",
    "football facts", "gta 6", "gaming facts", "minecraft", "roblox", "fortnite", "video game history",
    "movie facts", "anime facts", "true story", "life hacks", "did you know")] + \
    [(t, "es") for t in ("historia", "datos curiosos", "misterios", "biblia", "imperio romano", "ciencia", "videojuegos",
                         "gta 6")] + \
    [(t, "de") for t in ("Geschichte", "Fakten", "Weltraum")] + \
    [(t, "fr") for t in ("histoire", "le saviez-vous", "jeux vidéo")]
# a busca paga (100 unidades cada, pela API) fica nos temas principais; os outros vão só pelo yt-dlp
PRINCIPAIS = [("history", "en"), ("explained", "en"), ("what if", "en"), ("facts", "en"), ("gaming", "en"),
              ("bible", "en"), ("historia", "es"), ("curiosidades", "es")]
IDIOMAS_DO_TEMA = ("en", "es")
PEDIDO_DO_FILTRO = Path(__file__).parent / "pedidos" / "filtro-de-nichos.md"
FERRAMENTAS = ["Read", "Write", "Edit", "Skill"]  # Skill: o pedido manda seguir a fabrica-videos-dark e o humanizer


class Interrompida(Exception):
    """O painel fechou no meio da pesquisa."""


def termos(tema: str, idiomas: list[str] | None = None) -> list[tuple[str, str | None, str | None]]:
    """(termo, idioma, região). Com tema, cada termo dele em cada idioma escolhido; sem tema, os termos gerais dos
    idiomas escolhidos (todos, se nenhum)."""
    do_tema = [t.strip() for t in tema.split(",") if t.strip()]
    if do_tema:
        return [(t, i, REGIAO[i]) for t in do_tema for i in (idiomas or IDIOMAS_DO_TEMA)]
    return [(t, i, REGIAO[i]) for t, i in TERMOS_GERAIS if not idiomas or i in idiomas]


def termos_pagos(tema: str, idiomas: list[str] | None = None) -> list[tuple[str, str | None, str | None]]:
    """Os termos da busca do Google (100 unidades cada): com tema, os do tema; sem tema, só os principais."""
    if [t for t in tema.split(",") if t.strip()]:
        return termos(tema, idiomas)
    return [(t, i, REGIAO[i]) for t, i in PRINCIPAIS if not idiomas or i in idiomas]


def estimativa(tema: str, idiomas: list[str] | None = None) -> int:
    """As buscas pagas da primeira rodada, as da bola de neve e a conferência dos canais."""
    return ((len(termos_pagos(tema, idiomas)) * len(DURACOES_DA_BUSCA) + VIZINHOS) * CUSTO["search"]
            + LEITURAS_ESTIMADAS)


def calor(views_por_dia: int | None, melhor: int) -> str | None:
    """"quente", "aquecido" ou None (ainda frio), pela velocidade do canal e pelo melhor vídeo dele."""
    if melhor >= QUENTE_NO_VIDEO or (views_por_dia or 0) >= QUENTE_POR_DIA:
        return "quente"
    if melhor >= AQUECIDO_NO_VIDEO or (views_por_dia or 0) >= AQUECIDO_POR_DIA:
        return "aquecido"
    return None


def milhar(n: int | None) -> str:
    return "–" if n is None else f"{n:,}".replace(",", ".")


def desatualizada(criada_em: str) -> bool:
    return datetime.now() - datetime.fromisoformat(criada_em) > timedelta(days=VALIDADE_DIAS)


@dataclass
class Achado:
    canal_id: str
    nome: str = ""
    termo: str = ""
    criado_em: str | None = None
    inscritos: int | None = None
    views: int | None = None
    total_de_videos: int | None = None
    uploads: str | None = None
    conferido: bool = False                      # a API conferiu a data de criação e contou os vídeos
    videos: dict = field(default_factory=dict)   # código -> {titulo, views, duracao_s}

    def resumo(self) -> dict:
        vistos = sorted(self.videos.items(), key=lambda kv: -(kv[1].get("views") or 0))
        sucessos = sum(1 for _, v in vistos if (v.get("views") or 0) >= VIEWS_DE_SUCESSO)
        duracoes = sorted(v["duracao_s"] for _, v in vistos if v.get("duracao_s"))
        curto = duracoes[len(duracoes) // 2] <= 180 if duracoes else True
        melhor = max((v.get("views") or 0 for _, v in vistos), default=0)
        dias = views_por_dia = None
        if self.criado_em:  # a velocidade só com a data de criação conferida (sem a chave, fica de fora)
            criado = datetime.fromisoformat(self.criado_em.replace("Z", "+00:00"))
            dias = max(1, (datetime.now(timezone.utc) - criado).days)
            views_por_dia = round(self.views / dias) if self.views is not None else None
        return {"canal_id": self.canal_id, "nome": self.nome, "link": f"https://www.youtube.com/channel/{self.canal_id}",
                "criado_em": self.criado_em, "inscritos": self.inscritos, "views": self.views, "videos": self.total_de_videos,
                "sucessos": sucessos, "formato": "vertical" if curto else "longo", "termo": self.termo,
                "dias": dias, "views_por_dia": views_por_dia, "melhor": melhor, "calor": calor(views_por_dia, melhor),
                "top": [{"titulo": v.get("titulo", ""), "views": v.get("views"), "link": f"https://www.youtube.com/watch?v={k}"}
                        for k, v in vistos[:5]]}


@dataclass
class Busca:
    """Uma pesquisa em andamento: o que se pediu, o que foi achado e os avisos para a tela."""
    tema: str
    janela_dias: int
    idiomas: list[str] | None
    conta: ContaDoYouTube | None
    ytdlp: object
    andamento: callable
    parado: callable
    avisos: list[str] = field(default_factory=list)
    achados: dict[str, Achado] = field(default_factory=dict)
    soltos: dict[str, str] = field(default_factory=dict)  # vídeos do yt-dlp sem o canal: a API diz de quem são
    fora: set[str] = field(default_factory=set)           # canais já descartados (velhos): a bola de neve não lê de novo
    usa_api: bool = False

    @property
    def desde(self) -> datetime:
        return datetime.now(timezone.utc) - timedelta(days=self.janela_dias)

    def conferir_parada(self) -> None:
        if self.parado():
            raise Interrompida()

    def sem_cota(self, e: Exception) -> None:
        """A cota acabou (no painel ou no Google): segue pelo yt-dlp com o que já achou."""
        self.usa_api = False
        self.avisos.append(f"{e} A pesquisa seguiu pelo yt-dlp com o que já tinha achado, sem conferir a data de criação "
                           "dos canais que faltavam.")


def _buscar_pela_api(b: Busca) -> None:
    lista = termos_pagos(b.tema, b.idiomas)
    for i, (termo, idioma, regiao) in enumerate(lista):
        b.conferir_parada()
        b.andamento(f"Buscando \"{termo}\" no YouTube ({i + 1} de {len(lista)})...")
        for duracao in DURACOES_DA_BUSCA:
            for v in b.conta.buscar(termo, b.desde, duracao, idioma, regiao):
                b.achados.setdefault(v["canal_id"], Achado(v["canal_id"], v.get("canal") or "", termo))


def _buscar_pelo_ytdlp(b: Busca) -> None:
    """A visão ampla: cada tema nos Shorts desta semana, os mais vistos primeiro (e, na pesquisa com tema, também os do mês).
    Uma falha solta não para a busca; três seguidas, sim (o yt-dlp está quebrado ou o YouTube bloqueou)."""
    lista = list(dict.fromkeys(t for t, _i, _r in termos(b.tema, b.idiomas)))
    seguidas = 0
    for i, termo in enumerate(lista):
        b.conferir_parada()
        b.andamento(f"Buscando \"{termo}\" nos vídeos mais vistos da semana ({i + 1} de {len(lista)} temas, yt-dlp)...")
        try:
            _ler_busca_do_ytdlp(b, termo, termo)
            seguidas = 0
        except YtdlpFalhou as e:
            seguidas += 1
            if seguidas >= FALHAS_SEGUIDAS:
                b.avisos.append(f"A busca do yt-dlp falhou: {e}")
                return


def _ler_busca_do_ytdlp(b: Busca, busca: str, termo: str) -> None:
    for v in entradas(b.ytdlp.json(url_da_busca(busca, SEMANA_POR_VIEWS), VIDEOS_POR_BUSCA)):
        if v["canal_id"]:
            b.achados.setdefault(v["canal_id"], Achado(v["canal_id"], v["canal"] or "", termo))
        else:
            b.soltos.setdefault(v["id"], termo)


def frase_de_busca(titulo: str, palavras: int = 8) -> str | None:
    """As primeiras palavras do título, sem hashtag, emoji nem pontuação: "GTA 6 vs GTA 5: the water is INSANE 🤯 #gta6"
    vira "GTA 6 vs GTA 5 the water is". None se sobrar pouco."""
    import re
    limpo = re.sub(r"#\S+", " ", titulo)
    limpo = re.sub(r"[^\w\s]", " ", limpo)
    lista = limpo.split()[:palavras]
    return " ".join(lista) if len(lista) >= 2 else None


def _buscar_vizinhos(b: Busca, descartados: dict) -> None:
    """A bola de neve: os canais quentes mais rápidos ganham uma busca com o título do vídeo que estourou neles, na janela.
    Acha os canais que nasceram na mesma onda (o nicho quente de verdade tem vários)."""
    quentes = sorted((a for a in b.achados.values() if a.conferido and a.resumo()["calor"] == "quente"),
                     key=lambda a: -(a.resumo()["views_por_dia"] or 0))
    feitas: set[str] = set()
    for a in quentes:
        if len(feitas) >= VIZINHOS:
            break
        r = a.resumo()
        frase = frase_de_busca(r["top"][0]["titulo"]) if r["top"] else None
        if not frase or frase.lower() in feitas:
            continue
        feitas.add(frase.lower())
        b.conferir_parada()
        b.andamento(f"Procurando os canais vizinhos de {a.nome}: \"{frase}\"...")
        antes = set(b.achados)
        if b.usa_api:
            for v in b.conta.buscar(frase, b.desde, "short"):
                if v["canal_id"] not in b.fora:
                    b.achados.setdefault(v["canal_id"], Achado(v["canal_id"], v.get("canal") or "", f"vizinho de {a.nome}"))
        else:
            try:
                _ler_busca_do_ytdlp(b, frase, f"vizinho de {a.nome}")
            except YtdlpFalhou:
                continue
        if b.usa_api and set(b.achados) - antes:
            _conferir_pela_api(b, descartados)


def _conferir_pela_api(b: Busca, descartados: dict) -> None:
    """Data de criação, inscritos e views de cada canal ainda não conferido; os mais velhos que a janela saem; os outros têm
    os vídeos contados. Os já conferidos (numa rodada anterior) ficam como estão."""
    if b.soltos:
        soltos, b.soltos = b.soltos, {}
        for video, n in b.conta.numeros(list(soltos)).items():
            if n.get("canal_id"):
                b.achados.setdefault(n["canal_id"], Achado(n["canal_id"], n.get("canal") or "", soltos[video]))
    novos = [c for c, a in b.achados.items() if not a.conferido]
    b.andamento(f"Conferindo {len(novos)} canais: data de criação, inscritos e views...")
    info = b.conta.canais(novos)
    for canal_id in novos:
        dados = info.get(canal_id)
        criado = datetime.fromisoformat(dados["criado_em"].replace("Z", "+00:00")) if dados and dados.get("criado_em") else None
        if not dados or criado is None or criado < b.desde:
            descartados[f"criado há mais de {b.janela_dias} dias"] += 1
            del b.achados[canal_id]
            b.fora.add(canal_id)
            continue
        a = b.achados[canal_id]
        a.nome, a.criado_em, a.inscritos, a.views = dados["nome"] or a.nome, dados["criado_em"], dados["inscritos"], dados["views"]
        a.total_de_videos, a.uploads = dados["videos"], dados["uploads"]
    a_ler = [b.achados[c] for c in novos if c in b.achados]
    for i, a in enumerate(a_ler):
        b.conferir_parada()
        b.andamento(f"Lendo os vídeos de {a.nome} ({i + 1} de {len(a_ler)})...")
        ids = [v["id"] for v in b.conta.envios(a.uploads, paginas=1)] if a.uploads else []
        for codigo, n in (b.conta.numeros(ids) if ids else {}).items():
            a.videos[codigo] = {"titulo": n["titulo"], "views": n["visualizacoes"], "duracao_s": n["duracao_s"]}
        a.conferido = True


def _ler_pelas_abas(b: Busca) -> None:
    """Sem a API: as views de cada canal pelas abas Shorts e Vídeos do yt-dlp (sem a data de criação)."""
    faltam = [a for a in b.achados.values() if not a.conferido][:CANAIS_SEM_CHAVE]
    for i, a in enumerate(faltam):
        b.conferir_parada()
        b.andamento(f"Lendo os vídeos de {a.nome or a.canal_id} pelo yt-dlp ({i + 1} de {len(faltam)})...")
        for aba, duracao in (("shorts", 60), ("videos", None)):
            try:
                for v in entradas(b.ytdlp.json(url_da_aba(a.canal_id, aba), 30)):
                    a.videos.setdefault(v["id"], {"titulo": v["titulo"], "views": v["views"], "duracao_s": v["duracao"] or duracao})
            except YtdlpFalhou:
                continue


def minerar(b: Busca) -> dict:
    """Os números da pesquisa: candidatos (3+ sucessos), promissores (1 ou 2) e quantos ficaram de fora e por quê."""
    b.usa_api = b.conta is not None and b.conta.chave() is not None
    if b.usa_api and b.conta.usado() + estimativa(b.tema, b.idiomas) > LIMITE_DO_DIA:
        b.usa_api = False
        b.avisos.append("A cota do YouTube de hoje não dá para esta pesquisa: ela seguiu só pelo yt-dlp, sem conferir a data "
                        "de criação dos canais.")
    elif not b.usa_api:
        b.avisos.append("Sem a chave do YouTube, a pesquisa seguiu só pelo yt-dlp, sem conferir a data de criação dos canais. "
                        "Cadastre a chave em Configurações para a pesquisa completa.")
    frio = (f"ainda frio (menos de {milhar(AQUECIDO_POR_DIA)} views por dia e nenhum vídeo com "
            f"{milhar(AQUECIDO_NO_VIDEO)})")
    descartados = {f"criado há mais de {b.janela_dias} dias": 0, frio: 0}
    if b.usa_api:
        try:
            _buscar_pela_api(b)
        except (CotaDoDia, CotaDoGoogle) as e:
            b.sem_cota(e)
    _buscar_pelo_ytdlp(b)
    if b.usa_api:
        try:
            _conferir_pela_api(b, descartados)
        except (CotaDoDia, CotaDoGoogle) as e:
            b.sem_cota(e)
    try:
        _buscar_vizinhos(b, descartados)
    except (CotaDoDia, CotaDoGoogle) as e:
        b.sem_cota(e)
    if any(not a.conferido for a in b.achados.values()):
        _ler_pelas_abas(b)
    candidatos, promissores = [], []  # os quentes e os aquecidos (os nomes ficam: as pesquisas guardadas usam)
    for a in b.achados.values():
        r = a.resumo()
        r["conferido"] = a.conferido
        if r["calor"] == "quente":
            candidatos.append(r)
        elif r["calor"] == "aquecido":
            promissores.append(r)
        else:
            descartados[frio] += 1
    return {"candidatos": ordenar(candidatos), "promissores": ordenar(promissores), "descartados": descartados,
            "janela_dias": b.janela_dias, "nichos": []}


def ordenar(lista: list[dict]) -> list[dict]:
    """Aprovados pelo filtro primeiro e reprovados no fim; depois, os que crescem mais rápido (views por dia), mais
    sucessos e mais views."""
    def chave(c: dict):
        aprovado = (c.get("filtro") or {}).get("aprovado")
        return (0 if aprovado else 1 if aprovado is None else 2, -(c.get("views_por_dia") or 0), -c["sucessos"],
                -sum(t["views"] or 0 for t in c["top"]))
    return sorted(lista, key=chave)


def nichos_da_pesquisa(brutos, canais: list[dict]) -> list[dict]:
    """Os nichos que o Claude montou com os canais aprovados, com o calor (quente se algum canal é quente), quantos canais
    novos e a soma das views por dia. Os quentes primeiro e, dentro deles, os que crescem mais."""
    por_id = {c["canal_id"]: c for c in canais}
    nichos = []
    for n in brutos if isinstance(brutos, list) else []:
        if not isinstance(n, dict) or not n.get("nome"):
            continue
        ids = list(dict.fromkeys(i for i in (n.get("canais") or []) if i in por_id))
        if not ids:
            continue
        membros = [por_id[i] for i in ids]
        nichos.append({"nome": " ".join(str(n["nome"]).split())[:80],
                       "temas": [" ".join(str(t).split())[:120] for t in (n.get("temas") or []) if str(t).strip()][:8],
                       "por_que": n.get("por_que"), "angulo": n.get("angulo"), "canais": ids,
                       "calor": "quente" if any(m.get("calor") == "quente" for m in membros) else "aquecido",
                       "novos": len(ids), "views_por_dia": sum(m.get("views_por_dia") or 0 for m in membros)})
    return sorted(nichos, key=lambda n: (n["calor"] != "quente", -n["views_por_dia"], -n["novos"]))


class Mineradora:
    """Roda uma pesquisa por vez, ao lado da fila (não usa a placa de vídeo), e guarda tudo na pasta da pesquisa."""

    def __init__(self, ctx, claude):
        self.ctx, self.claude = ctx, claude  # um executor do Claude só da pesquisa: a fila tem o dela
        self._rodando: int | None = None
        self._trava = threading.Lock()
        self._parado = threading.Event()
        self.andamento = ""

    def conta(self, perfil_id: int) -> ContaDoYouTube:
        return ContaDoYouTube.do_perfil(self.ctx.cfg.pasta_dados, perfil_id, self.ctx.google)

    def ao_abrir(self) -> None:
        with self.ctx.banco.conexao() as con:
            con.execute("UPDATE pesquisa SET estado = 'falhou', mensagem = 'Interrompida: o painel fechou no meio.' "
                        "WHERE estado = 'rodando'")

    def iniciar(self, perfil, tema: str, janela_dias: int, idiomas: list[str] | None, nicho=None) -> int:
        """Começa a pesquisa (geral, no estúdio; ou de um nicho, na pasta dele). Uma por vez."""
        with self._trava:
            if self._rodando is not None:
                raise RuntimeError("já tem uma pesquisa rodando")
            base = Path(nicho["pasta"]) / "pesquisas" if nicho else Path(perfil["pasta_estudio"]) / "_pesquisas"
            pasta = estudio.nova_pasta_de_pesquisa(base, tema.split(",")[0].strip() or "Pesquisa geral")
            (pasta / "pedido.json").write_text(json.dumps({"tema": tema, "janela_dias": janela_dias, "idiomas": idiomas,
                                                           "criada_em": datetime.now().isoformat(timespec="seconds")},
                                                          ensure_ascii=False, indent=2), encoding="utf-8")
            with self.ctx.banco.conexao() as con:
                cur = con.execute("INSERT INTO pesquisa (perfil_id, nicho_id, tema, pasta, estado) VALUES (?, ?, ?, ?, 'rodando')",
                                  (perfil["id"], nicho["id"] if nicho else None, tema, str(pasta)))
            self._rodando = cur.lastrowid
            self._parado.clear()
            self.andamento = "Começando..."
        busca = Busca(tema, janela_dias, idiomas, self.conta(perfil["id"]), self.ctx.ytdlp,
                      lambda t: self._avisar(cur.lastrowid, t), self._parado.is_set)
        threading.Thread(target=self._rodar, args=(cur.lastrowid, perfil["id"], pasta, busca), daemon=True,
                         name="pesquisa-de-nichos").start()
        return cur.lastrowid

    def _avisar(self, pesquisa_id: int, texto: str) -> None:
        self.andamento = texto
        self.ctx.eventos.publicar("pesquisa", {"id": pesquisa_id, "andamento": texto})

    def _rodar(self, pesquisa_id: int, perfil_id: int, pasta: Path, busca: Busca) -> None:
        estado, mensagem = "concluida", None
        try:
            resultado = minerar(busca)
            resultado["unidades"] = busca.conta.usado()
            (pasta / "candidatos.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
            if resultado["candidatos"] or resultado["promissores"]:
                busca.conferir_parada()
                self._avisar(pesquisa_id, "O Claude está julgando os canais pelas regras da Fábrica...")
                self._filtrar(perfil_id, pasta, busca, resultado)
                resultado["candidatos"], resultado["promissores"] = ordenar(resultado["candidatos"]), ordenar(resultado["promissores"])
                resultado["nichos"] = nichos_da_pesquisa(resultado.pop("_nichos", None),
                                                         resultado["candidatos"] + resultado["promissores"])
            resultado["avisos"] = busca.avisos
            (pasta / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
            (pasta / "relatorio.md").write_text(relatorio(busca.tema, resultado), encoding="utf-8")
        except Interrompida:
            estado, mensagem = "falhou", "Interrompida: o painel fechou no meio."
        except ErroDoYouTube as e:
            estado, mensagem = "falhou", str(e)
        except Exception as e:  # noqa: BLE001 (a pesquisa não pode ficar "rodando" para sempre)
            estado, mensagem = "falhou", f"Erro inesperado: {type(e).__name__}: {e}"
        with self.ctx.banco.conexao() as con:
            con.execute("UPDATE pesquisa SET estado = ?, mensagem = ? WHERE id = ?", (estado, mensagem, pesquisa_id))
        with self._trava:
            self._rodando = None
        self._avisar(pesquisa_id, "Pesquisa pronta." if estado == "concluida" else mensagem or "")

    def _filtrar(self, perfil_id: int, pasta: Path, busca: Busca, resultado: dict) -> None:
        """O julgamento do Claude entra em cada canal; se ele não puder agora, os números ficam e o aviso explica."""
        from servidor.etapas import EsperandoConta, FalhaDaEtapa
        sem_data = any(not c["conferido"] for c in resultado["candidatos"] + resultado["promissores"])
        conferencia = ("lidos pelo yt-dlp, sem a chave do YouTube: a data de criação não foi conferida, então a regra das 3 "
                       "semanas fica com você (desconfie de canal com muitos vídeos antigos)" if sem_data
                       else "conferidos na YouTube Data API")
        texto = PEDIDO_DO_FILTRO.read_text(encoding="utf-8").format(
            tema=busca.tema or "pesquisa geral (sem tema)", conferencia=conferencia,
            candidatos=json.dumps(resultado["candidatos"] + resultado["promissores"], ensure_ascii=False, indent=1))
        julgados: dict = {}
        motivo = None
        try:
            r = self.ctx.etapas.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=texto, ferramentas=FERRAMENTAS), perfil_id,
                                                 lambda _t: None, claude=self.claude)
            if r.ok and (pasta / "filtro.json").is_file():
                filtro = json.loads((pasta / "filtro.json").read_text(encoding="utf-8"))
                julgados = {j["canal_id"]: j for j in filtro["canais"]}
                resultado["_nichos"] = filtro.get("nichos")  # tarefa 42: os canais aprovados juntos em nichos, com os temas
            else:
                motivo = r.mensagem or "ele terminou sem o julgamento"
        except (EsperandoConta, FalhaDaEtapa, ClaudeNaoInstalado) as e:
            motivo = getattr(e, "mensagem", None) or str(e)
        except (OSError, ValueError, KeyError, TypeError):
            motivo = "o julgamento que ele escreveu não deu para ler"
        if motivo:
            busca.avisos.append(f"O Claude não conseguiu julgar os canais agora ({motivo}). Os números estão aí.")
        for c in resultado["candidatos"] + resultado["promissores"]:
            j = julgados.get(c["canal_id"])
            c["filtro"] = None if j is None else {k: j.get(k) for k in ("aprovado", "motivo", "nicho_sugerido", "nome_brasileiro", "angulo")}

    def parar(self) -> None:
        """Painel fechando: a pesquisa para no próximo passo, e o yt-dlp e o Claude dela param agora."""
        self._parado.set()
        self.claude.parar()
        self.ctx.ytdlp.parar()


def relatorio(tema: str, r: dict) -> str:
    linhas = [f"# Pesquisa de nichos: {tema or 'pesquisa geral'}", "",
              f"Canais gringos criados nos últimos {r['janela_dias']} dias. Quente: {milhar(QUENTE_POR_DIA)} views por dia "
              f"desde a criação, ou um vídeo com {milhar(QUENTE_NO_VIDEO)}; aquecido: {milhar(AQUECIDO_POR_DIA)} por dia, ou um "
              f"vídeo com {milhar(AQUECIDO_NO_VIDEO)}. Vale por {VALIDADE_DIAS} dias.", ""]
    if r.get("nichos"):
        linhas += ["## Nichos", ""]
        for n in r["nichos"]:
            linhas.append(f"- **{n['nome']}** ({n['calor']}): {n['novos']} canais novos, {milhar(n['views_por_dia'])} views por "
                          f"dia somadas. Temas: {'; '.join(n['temas'])}." + (f" {n['por_que']}" if n.get("por_que") else ""))
        linhas.append("")
    for titulo, lista in (("Canais quentes", r["candidatos"]), ("Canais aquecidos (acompanhar)", r["promissores"])):
        linhas += [f"## {titulo}", ""]
        for c in lista:
            f = c.get("filtro") or {}
            veredito = "" if not f else (" (aprovado pelo filtro)" if f.get("aprovado") else f" (fora pelo filtro: {f.get('motivo')})")
            velocidade = f"{milhar(c.get('views_por_dia'))} views por dia, " if c.get("views_por_dia") is not None else ""
            linhas.append(f"- {c['nome']}{veredito}: {velocidade}{c['sucessos']} vídeos com 100 mil+, {milhar(c['inscritos'])} "
                          f"inscritos, criado em {(c['criado_em'] or 'data não conferida')[:10]}, {c['formato']}. {c['link']}")
        linhas.append("")
    linhas += ["## Ficaram de fora", ""] + [f"- {motivo}: {n}" for motivo, n in r["descartados"].items()]
    if r.get("avisos"):
        linhas += ["", "## Avisos", ""] + [f"- {a}" for a in r["avisos"]]
    return "\n".join(linhas) + "\n"


def contexto_do_nicho(pasta_do_nicho: Path, candidato: dict, pasta_da_pesquisa: Path, criada_em: str) -> None:
    f = candidato.get("filtro") or {}
    contexto.acrescentar_secao(pasta_do_nicho, "Canal modelo (da pesquisa de nichos)", "\n".join([
        f"- {candidato['nome']}: {candidato['link']}",
        f"- Números da pesquisa de {datetime.fromisoformat(criada_em):%d/%m/%Y}: criado em "
        f"{(candidato['criado_em'] or 'data não conferida')[:10]}, {milhar(candidato['inscritos'])} inscritos, "
        f"{candidato['sucessos']} vídeos com 100 mil views ou mais.",
        *[f"- \"{t['titulo']}\": {milhar(t['views'])} views" for t in candidato["top"][:3]],
        *([f"- Filtro do Claude: {f.get('motivo')}. Ângulo para o Brasil: {f.get('angulo')}."] if f else []),
        f"- A pesquisa completa está em {pasta_da_pesquisa}."]))
