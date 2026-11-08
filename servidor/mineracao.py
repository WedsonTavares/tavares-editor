"""A pesquisa dos nichos aquecidos (tarefa 12, decisões Q7, Q17 e Q36; método da Fábrica de Nichos).

Acha canais gringos novos (criados há até 21 dias) que já têm 3 ou mais vídeos com 100 mil views:
1. busca: com a chave, a busca do Google pelos vídeos mais vistos da janela (100 unidades cada) e, sempre, a busca interna
   do YouTube pelo yt-dlp com o filtro "Shorts deste mês" (sem cota);
2. confere com a API a data de criação, os inscritos e as views de cada canal, e conta os vídeos com 100 mil views;
3. o Claude julga pelas regras da Fábrica (tema universal adaptável ao Brasil, sem compilação de terceiros, sem
   personagem com dono, sem rosto ou voz de famosos) e sugere o nicho, o nome brasileiro e o ângulo.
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

JANELA_PADRAO = 21
VIEWS_DE_SUCESSO, SUCESSOS_PARA_VALIDAR = 100_000, 3
VALIDADE_DIAS = 7
SHORTS_DO_MES = "EgQIBBAJ"            # filtro da busca do YouTube: Shorts, enviados este mês
DURACOES_DA_BUSCA = ("short", None)   # pela API: Shorts (menos de 4 min) e qualquer duração
LEITURAS_ESTIMADAS = 60               # conferir os canais achados (2 unidades por canal novo)
CANAIS_SEM_CHAVE = 40                 # sem a API, quantos canais o yt-dlp abre (cada um leva uns segundos)
REGIAO = {"en": "US", "es": "MX", "de": "DE", "fr": "FR"}
# pesquisa geral: termos que trazem canais "dark" de história, explicações e Bíblia em inglês, espanhol, alemão e francês
TERMOS_GERAIS = [("history", "en"), ("explained", "en"), ("bible", "en"), ("what if", "en"),
                 ("historia", "es"), ("biblia", "es"), ("Geschichte", "de"), ("histoire", "fr")]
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


def estimativa(tema: str, idiomas: list[str] | None = None) -> int:
    return len(termos(tema, idiomas)) * len(DURACOES_DA_BUSCA) * CUSTO["search"] + LEITURAS_ESTIMADAS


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
        return {"canal_id": self.canal_id, "nome": self.nome, "link": f"https://www.youtube.com/channel/{self.canal_id}",
                "criado_em": self.criado_em, "inscritos": self.inscritos, "views": self.views, "videos": self.total_de_videos,
                "sucessos": sucessos, "formato": "vertical" if curto else "longo", "termo": self.termo,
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
    lista = termos(b.tema, b.idiomas)
    for i, (termo, idioma, regiao) in enumerate(lista):
        b.conferir_parada()
        b.andamento(f"Buscando \"{termo}\" no YouTube ({i + 1} de {len(lista)})...")
        for duracao in DURACOES_DA_BUSCA:
            for v in b.conta.buscar(termo, b.desde, duracao, idioma, regiao):
                b.achados.setdefault(v["canal_id"], Achado(v["canal_id"], v.get("canal") or "", termo))


def _buscar_pelo_ytdlp(b: Busca) -> None:
    for termo in dict.fromkeys(t for t, _i, _r in termos(b.tema, b.idiomas)):
        b.conferir_parada()
        b.andamento(f"Buscando \"{termo}\" nos Shorts deste mês (yt-dlp)...")
        try:
            for v in entradas(b.ytdlp.json(url_da_busca(termo, SHORTS_DO_MES), 40)):
                if v["canal_id"]:
                    b.achados.setdefault(v["canal_id"], Achado(v["canal_id"], v["canal"] or "", termo))
                else:
                    b.soltos.setdefault(v["id"], termo)
        except YtdlpFalhou as e:
            b.avisos.append(f"A busca do yt-dlp falhou: {e}")
            return


def _conferir_pela_api(b: Busca, descartados: dict) -> None:
    """Data de criação, inscritos e views de cada canal; os mais velhos que a janela saem; os outros têm os vídeos contados."""
    if b.soltos:
        for video, n in b.conta.numeros(list(b.soltos)).items():
            if n.get("canal_id"):
                b.achados.setdefault(n["canal_id"], Achado(n["canal_id"], n.get("canal") or "", b.soltos[video]))
    b.andamento(f"Conferindo {len(b.achados)} canais: data de criação, inscritos e views...")
    info = b.conta.canais(list(b.achados))
    for canal_id in list(b.achados):
        dados = info.get(canal_id)
        criado = datetime.fromisoformat(dados["criado_em"].replace("Z", "+00:00")) if dados and dados.get("criado_em") else None
        if not dados or criado is None or criado < b.desde:
            descartados[f"criado há mais de {b.janela_dias} dias"] += 1
            del b.achados[canal_id]
            continue
        a = b.achados[canal_id]
        a.nome, a.criado_em, a.inscritos, a.views = dados["nome"] or a.nome, dados["criado_em"], dados["inscritos"], dados["views"]
        a.total_de_videos, a.uploads = dados["videos"], dados["uploads"]
    for i, a in enumerate(b.achados.values()):
        b.conferir_parada()
        b.andamento(f"Contando os vídeos de sucesso de {a.nome} ({i + 1} de {len(b.achados)})...")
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
    descartados = {f"criado há mais de {b.janela_dias} dias": 0, "sem vídeo com 100 mil views": 0}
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
    if any(not a.conferido for a in b.achados.values()):
        _ler_pelas_abas(b)
    candidatos, promissores = [], []
    for a in b.achados.values():
        r = a.resumo()
        r["conferido"] = a.conferido
        (candidatos if r["sucessos"] >= SUCESSOS_PARA_VALIDAR else promissores if r["sucessos"] else []).append(r)
        if not r["sucessos"]:
            descartados["sem vídeo com 100 mil views"] += 1
    return {"candidatos": ordenar(candidatos), "promissores": ordenar(promissores), "descartados": descartados,
            "janela_dias": b.janela_dias}


def ordenar(lista: list[dict]) -> list[dict]:
    """Aprovados pelo filtro primeiro e reprovados no fim; depois, mais sucessos e mais views."""
    def chave(c: dict):
        aprovado = (c.get("filtro") or {}).get("aprovado")
        return (0 if aprovado else 1 if aprovado is None else 2, -c["sucessos"], -sum(t["views"] or 0 for t in c["top"]))
    return sorted(lista, key=chave)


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
                julgados = {j["canal_id"]: j for j in json.loads((pasta / "filtro.json").read_text(encoding="utf-8"))["canais"]}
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
              f"Canais gringos criados nos últimos {r['janela_dias']} dias com {SUCESSOS_PARA_VALIDAR} ou mais vídeos de "
              f"{milhar(VIEWS_DE_SUCESSO)} views. Vale por {VALIDADE_DIAS} dias.", ""]
    for titulo, lista in (("Candidatos", r["candidatos"]), ("Promissores (1 ou 2 sucessos: acompanhar)", r["promissores"])):
        linhas += [f"## {titulo}", ""]
        for c in lista:
            f = c.get("filtro") or {}
            veredito = "" if not f else (" (aprovado pelo filtro)" if f.get("aprovado") else f" (fora pelo filtro: {f.get('motivo')})")
            linhas.append(f"- {c['nome']}{veredito}: {c['sucessos']} vídeos com 100 mil+, {milhar(c['inscritos'])} inscritos, "
                          f"criado em {(c['criado_em'] or 'data não conferida')[:10]}, {c['formato']}. {c['link']}")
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
