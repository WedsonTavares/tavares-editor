"""A pesquisa dos nichos aquecidos (tarefa 12, decisões Q7, Q17 e Q36; método da Fábrica de Nichos).

Acha canais gringos novos (criados há até 21 dias) que já têm 3 ou mais vídeos com 100 mil views:
1. busca: com a chave, a busca do Google pelos vídeos mais vistos dos últimos 21 dias (100 unidades cada) e, sempre, a
   busca interna do YouTube pelo yt-dlp com o filtro "Shorts deste mês" (sem cota);
2. confere com a API a data de criação, os inscritos e as views de cada canal, e conta os vídeos com 100 mil views;
3. o Claude julga pelas regras da Fábrica (tema universal adaptável ao Brasil, sem compilação de terceiros, sem
   personagem com dono, sem rosto ou voz de famosos) e sugere o nicho, o nome brasileiro e o ângulo.
Sem chave ou sem cota, segue só pelo yt-dlp (sem a data de criação conferida) e avisa. A pesquisa fica guardada na pasta
_pesquisas do estúdio e vence em 7 dias (ressalva do Wedson na Q36: o que viraliza muda rápido).
"""
import json
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from servidor import contexto
from servidor.claude import PedidoClaude
from servidor.nomes import nome_de_pasta
from servidor.youtube import ContaDoYouTube, ErroDoYouTube
from servidor.ytdlp import YtdlpFalhou, entradas, url_da_aba, url_da_busca

JANELA_PADRAO = 21
VIEWS_DE_SUCESSO, SUCESSOS_PARA_VALIDAR = 100_000, 3
VALIDADE_DIAS = 7
SHORTS_DO_MES = "EgQIBBAJ"  # filtro da busca do YouTube: Shorts, enviados este mês
DURACOES = ("short", None)  # pela API: Shorts (menos de 4 min) e qualquer duração
CUSTO_DA_BUSCA, LEITURAS_ESTIMADAS = 100, 60
CANAIS_SEM_CHAVE = 40       # sem a API, quantos canais o yt-dlp abre (cada um leva uns segundos)
# pesquisa geral: termos que trazem canais "dark" de história, explicações e Bíblia em inglês, espanhol, alemão e francês
TERMOS_GERAIS = [("history", "en", "US"), ("explained", "en", "US"), ("bible", "en", "US"), ("what if", "en", "US"),
                 ("historia", "es", "MX"), ("biblia", "es", "MX"), ("Geschichte", "de", "DE"), ("histoire", "fr", "FR")]
PEDIDO_DO_FILTRO = Path(__file__).parent / "pedidos" / "filtro-de-nichos.md"
FERRAMENTAS = ["Read", "Write", "Edit"]


def termos(tema: str) -> list[tuple[str, str | None, str | None]]:
    """Com tema, os termos dele (separados por vírgula, em inglês ou espanhol: a busca é de canais gringos)."""
    do_tema = [(t.strip(), None, None) for t in tema.split(",") if t.strip()]
    return do_tema or TERMOS_GERAIS


def estimativa(tema: str) -> int:
    return len(termos(tema)) * len(DURACOES) * CUSTO_DA_BUSCA + LEITURAS_ESTIMADAS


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
    videos: dict = field(default_factory=dict)  # código -> {titulo, views, duracao_s}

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


def minerar(conta: ContaDoYouTube | None, ytdlp, tema: str, janela_dias: int, avisos: list[str], andamento) -> dict:
    """Os números da pesquisa: candidatos (3+ sucessos), promissores (1 ou 2) e quantos ficaram de fora e por quê."""
    desde = datetime.now(timezone.utc) - timedelta(days=janela_dias)
    lista = termos(tema)
    achados: dict[str, Achado] = {}
    soltos: dict[str, str] = {}  # vídeos do yt-dlp sem o canal na resposta: a API diz de quem são
    usa_api = conta is not None and conta.chave() is not None
    if usa_api and conta.usado() + estimativa(tema) > 10_000:
        avisos.append("A cota do YouTube de hoje não dá para esta pesquisa: ela seguiu só pelo yt-dlp, sem conferir a data de "
                      "criação dos canais.")
        usa_api = False
    elif not usa_api:
        avisos.append("Sem a chave do YouTube, a pesquisa seguiu só pelo yt-dlp, sem conferir a data de criação dos canais. "
                      "Cadastre a chave em Configurações para a pesquisa completa.")

    if usa_api:
        for i, (termo, idioma, regiao) in enumerate(lista):
            andamento(f"Buscando \"{termo}\" no YouTube ({i + 1} de {len(lista)})...")
            for duracao in DURACOES:
                for v in conta.buscar(termo, desde, duracao, idioma, regiao):
                    achados.setdefault(v["canal_id"], Achado(v["canal_id"], v.get("canal") or "", termo))
    for termo, _idioma, _regiao in lista:
        andamento(f"Buscando \"{termo}\" nos Shorts deste mês (yt-dlp)...")
        try:
            for v in entradas(ytdlp.json(url_da_busca(termo, SHORTS_DO_MES), 40)):
                if v["canal_id"]:
                    achados.setdefault(v["canal_id"], Achado(v["canal_id"], v["canal"] or "", termo))
                else:
                    soltos.setdefault(v["id"], termo)
        except YtdlpFalhou as e:
            avisos.append(f"A busca do yt-dlp falhou: {e}")
            break

    descartados = {"criado há mais de %d dias" % janela_dias: 0, "sem vídeo com 100 mil views": 0}
    if usa_api:
        if soltos:
            for video, numeros in conta.numeros(list(soltos)).items():
                if numeros.get("canal_id"):
                    achados.setdefault(numeros["canal_id"], Achado(numeros["canal_id"], numeros.get("canal") or "", soltos[video]))
        andamento(f"Conferindo {len(achados)} canais: data de criação, inscritos e views...")
        info = conta.canais(list(achados))
        for canal_id in list(achados):
            dados = info.get(canal_id)
            criado = datetime.fromisoformat(dados["criado_em"].replace("Z", "+00:00")) if dados and dados.get("criado_em") else None
            if not dados or criado is None or criado < desde:
                descartados["criado há mais de %d dias" % janela_dias] += 1
                del achados[canal_id]
                continue
            a = achados[canal_id]
            a.nome, a.criado_em, a.inscritos, a.views = dados["nome"] or a.nome, dados["criado_em"], dados["inscritos"], dados["views"]
            a.total_de_videos, a.uploads = dados["videos"], dados["uploads"]
        for i, a in enumerate(achados.values()):
            andamento(f"Contando os vídeos de sucesso de {a.nome} ({i + 1} de {len(achados)})...")
            ids = [v["id"] for v in conta.envios(a.uploads, paginas=1)] if a.uploads else []
            for codigo, n in (conta.numeros(ids) if ids else {}).items():
                a.videos[codigo] = {"titulo": n["titulo"], "views": n["visualizacoes"], "duracao_s": n["duracao_s"]}
    else:
        for i, a in enumerate(list(achados.values())[:CANAIS_SEM_CHAVE]):
            andamento(f"Lendo os vídeos de {a.nome or a.canal_id} pelo yt-dlp ({i + 1})...")
            for aba, duracao in (("shorts", 60), ("videos", None)):
                try:
                    for v in entradas(ytdlp.json(url_da_aba(a.canal_id, aba), 30)):
                        a.videos.setdefault(v["id"], {"titulo": v["titulo"], "views": v["views"], "duracao_s": v["duracao"] or duracao})
                except YtdlpFalhou:
                    continue

    candidatos, promissores = [], []
    for a in achados.values():
        r = a.resumo()
        if r["sucessos"] >= SUCESSOS_PARA_VALIDAR:
            candidatos.append(r)
        elif r["sucessos"] > 0:
            promissores.append(r)
        else:
            descartados["sem vídeo com 100 mil views"] += 1
    return {"candidatos": ordenar(candidatos), "promissores": ordenar(promissores), "descartados": descartados}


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
        self.andamento = ""

    def conta(self, perfil_id: int) -> ContaDoYouTube:
        return ContaDoYouTube(self.ctx.cfg.pasta_dados / "perfis" / str(perfil_id), self.ctx.google)

    def ao_abrir(self) -> None:
        with self.ctx.banco.conexao() as con:
            con.execute("UPDATE pesquisa SET estado = 'falhou', mensagem = 'Interrompida: o painel fechou no meio.' "
                        "WHERE estado = 'rodando'")

    def iniciar(self, perfil, tema: str, janela_dias: int) -> int:
        with self._trava:
            if self._rodando is not None:
                raise RuntimeError("já tem uma pesquisa rodando")
            agora = datetime.now()
            rotulo = tema.split(",")[0].strip() or "Pesquisa geral"
            pasta = Path(perfil["pasta_estudio"]) / "_pesquisas" / nome_de_pasta(f"{agora:%Y-%m-%d %Hh%M} - {rotulo}")
            pasta.mkdir(parents=True, exist_ok=True)
            (pasta / "pedido.json").write_text(json.dumps({"tema": tema, "janela_dias": janela_dias,
                                                           "criada_em": agora.isoformat(timespec="seconds")},
                                                          ensure_ascii=False, indent=2), encoding="utf-8")
            with self.ctx.banco.conexao() as con:
                cur = con.execute("INSERT INTO pesquisa (perfil_id, tema, pasta, estado) VALUES (?, ?, ?, 'rodando')",
                                  (perfil["id"], tema, str(pasta)))
            self._rodando = cur.lastrowid
            self.andamento = "Começando..."
        threading.Thread(target=self._rodar, args=(cur.lastrowid, perfil["id"], pasta, tema, janela_dias), daemon=True,
                         name="pesquisa-de-nichos").start()
        return cur.lastrowid

    def _avisar(self, pesquisa_id: int, texto: str) -> None:
        self.andamento = texto
        self.ctx.eventos.publicar("pesquisa", {"id": pesquisa_id, "andamento": texto})

    def _rodar(self, pesquisa_id: int, perfil_id: int, pasta: Path, tema: str, janela_dias: int) -> None:
        avisos: list[str] = []
        estado, mensagem = "concluida", None
        try:
            conta = self.conta(perfil_id)
            resultado = minerar(conta, self.ctx.ytdlp, tema, janela_dias, avisos, lambda t: self._avisar(pesquisa_id, t))
            resultado["unidades"] = conta.usado()
            (pasta / "candidatos.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
            if resultado["candidatos"] or resultado["promissores"]:
                self._avisar(pesquisa_id, "O Claude está julgando os canais pelas regras da Fábrica...")
                self._filtrar(perfil_id, pasta, tema, resultado, avisos)
                resultado["candidatos"], resultado["promissores"] = ordenar(resultado["candidatos"]), ordenar(resultado["promissores"])
            resultado["avisos"] = avisos
            (pasta / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
            (pasta / "relatorio.md").write_text(relatorio(tema, resultado), encoding="utf-8")
        except ErroDoYouTube as e:
            estado, mensagem = "falhou", str(e)
        except Exception as e:  # noqa: BLE001 (a pesquisa não pode ficar "rodando" para sempre)
            estado, mensagem = "falhou", f"Erro inesperado: {e}"
        with self.ctx.banco.conexao() as con:
            con.execute("UPDATE pesquisa SET estado = ?, mensagem = ? WHERE id = ?", (estado, mensagem, pesquisa_id))
        with self._trava:
            self._rodando = None
        self._avisar(pesquisa_id, "Pesquisa pronta." if estado == "concluida" else mensagem or "")

    def _filtrar(self, perfil_id: int, pasta: Path, tema: str, resultado: dict, avisos: list[str]) -> None:
        """O julgamento do Claude entra em cada canal; se ele não puder agora, os números ficam e o aviso explica."""
        from servidor.etapas import EsperandoConta, FalhaDaEtapa
        texto = PEDIDO_DO_FILTRO.read_text(encoding="utf-8").format(
            tema=tema or "pesquisa geral (sem tema)",
            candidatos=json.dumps(resultado["candidatos"] + resultado["promissores"], ensure_ascii=False, indent=1))
        julgados: dict = {}
        try:
            r = self.ctx.etapas.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=texto, ferramentas=FERRAMENTAS), perfil_id,
                                                 lambda _t: None, claude=self.claude)
            if r.ok and (pasta / "filtro.json").is_file():
                julgados = {j["canal_id"]: j for j in json.loads((pasta / "filtro.json").read_text(encoding="utf-8"))["canais"]}
            else:
                avisos.append("O Claude não conseguiu julgar os canais agora" + (f" ({r.mensagem})" if r.mensagem else "") +
                              ". Os números estão aí.")
        except (EsperandoConta, FalhaDaEtapa) as e:
            avisos.append(f"O Claude não conseguiu julgar os canais agora ({getattr(e, 'mensagem', None) or e}). Os números estão aí.")
        except (OSError, ValueError, KeyError, TypeError):
            avisos.append("O Claude devolveu um julgamento que não deu para ler. Os números estão aí.")
        for lista in (resultado["candidatos"], resultado["promissores"]):
            for c in lista:
                j = julgados.get(c["canal_id"])
                c["filtro"] = None if j is None else {k: j.get(k) for k in ("aprovado", "motivo", "nicho_sugerido", "nome_brasileiro", "angulo")}

    def parar(self) -> None:
        self.claude.parar()
        parar_ytdlp = getattr(self.ctx.ytdlp, "parar", None)
        if parar_ytdlp:
            parar_ytdlp()


def relatorio(tema: str, r: dict) -> str:
    linhas = [f"# Pesquisa de nichos: {tema or 'pesquisa geral'}", "",
              f"Canais gringos criados há até {JANELA_PADRAO} dias com {SUCESSOS_PARA_VALIDAR} ou mais vídeos de "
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


def contexto_do_nicho(pasta_do_nicho: Path, candidato: dict, pasta_da_pesquisa: Path) -> None:
    f = candidato.get("filtro") or {}
    contexto.acrescentar_secao(pasta_do_nicho, "Canal modelo (da pesquisa de nichos)", "\n".join([
        f"- {candidato['nome']}: {candidato['link']}",
        f"- Criado em {(candidato['criado_em'] or 'data não conferida')[:10]}, {milhar(candidato['inscritos'])} inscritos, "
        f"{candidato['sucessos']} vídeos com 100 mil views ou mais.",
        *[f"- \"{t['titulo']}\": {milhar(t['views'])} views" for t in candidato["top"][:3]],
        *([f"- Filtro do Claude: {f.get('motivo')}. Ângulo para o Brasil: {f.get('angulo')}."] if f else []),
        f"- A pesquisa completa está em {pasta_da_pesquisa}."]))
