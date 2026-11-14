"""Tarefa 100, o 3.0: o vídeo longo deitado, feito em takes (pedido do Wedson em 13/11: "fiz o bloco um e vejo se fica bom
[...] bloco um sem defeitos avança pro 2, pode chamar de take 1").

O roteiro do vídeo longo é o roteiro.md de sempre (uma fala por linha), com os takes e os capítulos marcados em "## Roteiro":

    ### Take 1
    #### Capítulo 1: A noite de 24 de fevereiro
    (as falas)
    #### Capítulo 2: ...

Cada take vira um vídeo filho, com a sua aprovação; cada capítulo entra na tela e na descrição do vídeo.
"""
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from servidor import contexto

TAKES_MIN, TAKES_MAX = 3, 6            # o primeiro longo tem 4 takes de uns 3 minutos
CAPITULOS_MIN, CAPITULOS_MAX = 2, 4    # por take: uns 3 capítulos de 1 minuto, como os 12 do longo do Isso Virou História
PALAVRAS_MIN, PALAVRAS_MAX = 1200, 2600  # uns 8 a 17 minutos de fala, a 150 palavras por minuto (o alvo: 12 minutos)

TAKE = re.compile(r"^###\s+Take\s+(\d+)\s*$", re.I)
CAPITULO = re.compile(r"^####\s+Cap[ií]tulo\s+(\d+)\s*[:\-–]\s*(.+?)\s*$", re.I)


@dataclass
class Capitulo:
    numero: int
    nome: str
    falas: list[str] = field(default_factory=list)


@dataclass
class Take:
    numero: int
    capitulos: list[Capitulo] = field(default_factory=list)

    @property
    def falas(self) -> list[str]:
        return [f for c in self.capitulos for f in c.falas]


def _secao_do_roteiro(texto: str) -> list[str]:
    """As linhas de "## Roteiro" até a próxima seção de nível 2 (ou o fim)."""
    linhas, dentro = [], False
    for linha in texto.splitlines():
        if re.match(r"^##\s+Roteiro\s*$", linha, re.I):
            dentro = True
            continue
        if dentro and re.match(r"^##\s+\S", linha) and not linha.startswith("###"):
            break
        if dentro:
            linhas.append(linha)
    return linhas


def dividir(texto: str) -> list[Take]:
    """Os takes e os capítulos do roteiro longo, na ordem em que aparecem."""
    resultado: list[Take] = []
    for linha in _secao_do_roteiro(texto):
        linha = linha.strip()
        if (m := TAKE.match(linha)):
            resultado.append(Take(int(m.group(1))))
        elif (m := CAPITULO.match(linha)):
            if not resultado:
                resultado.append(Take(1))
            resultado[-1].capitulos.append(Capitulo(int(m.group(1)), m.group(2)))
        elif linha and not linha.startswith("#") and resultado and resultado[-1].capitulos:
            resultado[-1].capitulos[-1].falas.append(linha)
    return resultado


def palavras(partes: list[Take]) -> int:
    return sum(len(re.findall(r"\w+", f)) for t in partes for f in t.falas)


def problemas(texto: str) -> list[str]:
    """O que falta na forma do roteiro longo para o painel fazer os takes (vazio: está certo)."""
    partes = dividir(texto)
    if not partes:
        return ["o roteiro não tem os takes: em \"## Roteiro\", cada take começa com \"### Take 1\", \"### Take 2\"…, e cada "
                "capítulo com \"#### Capítulo 1: nome\""]
    erros = []
    if not TAKES_MIN <= len(partes) <= TAKES_MAX:
        erros.append(f"o roteiro tem {len(partes)} takes: são de {TAKES_MIN} a {TAKES_MAX} (o ideal são 4, de uns 3 minutos)")
    if [t.numero for t in partes] != list(range(1, len(partes) + 1)):
        erros.append("os takes têm de vir numerados em sequência: Take 1, Take 2, Take 3…")
    for t in partes:
        if not CAPITULOS_MIN <= len(t.capitulos) <= CAPITULOS_MAX:
            erros.append(f"o Take {t.numero} tem {len(t.capitulos)} capítulo(s): cada take tem de {CAPITULOS_MIN} a "
                         f"{CAPITULOS_MAX} capítulos (uns 3, de 1 minuto)")
        for c in t.capitulos:
            if not c.falas:
                erros.append(f"o Capítulo {c.numero} ({c.nome}) está sem falas")
    numeros = [c.numero for t in partes for c in t.capitulos]
    if numeros != list(range(1, len(numeros) + 1)):
        erros.append("os capítulos têm de vir numerados em sequência no vídeo inteiro: Capítulo 1, 2, 3… (o Take 2 continua "
                     "de onde o Take 1 parou)")
    total = palavras(partes)
    if not PALAVRAS_MIN <= total <= PALAVRAS_MAX:
        erros.append(f"a fala tem {total} palavras (uns {round(total / 150)} minutos): o vídeo longo tem de "
                     f"{PALAVRAS_MIN} a {PALAVRAS_MAX} palavras, uns 8 a 17 minutos (o alvo é 12)")
    return erros


# ------------------------------------------------------------------------------------------------ os takes no painel
PASTA = "takes"
CAMERA_INICIAL = "camera_inicial.json"  # a câmera em que o take anterior parou (o take começa nela)
DO_TAKE = "take.json"  # o número do take, quantos são e os capítulos dele (do roteiro aprovado do vídeo longo)
JUNCAO, EMENDAS = "capitulos.json", "emendas.json"  # o que a junção (motores/mapa/juntar.py) grava na pasta do longo
SEM_TAKES = "(relacao IS NULL OR relacao != 'take')"  # o take não é um vídeo do canal: fica fora do placar e das listas
CAPA_DO_TAKE = re.compile(r"^\s*T?(\d+)\s*:\s*(\S+)\s*$", re.I)  # "T2:S05": a cena S05 do Take 2
TELA = "Deitado, 1920x1080: um take do vídeo longo"
FEITO_NOS_TAKES = "Feito nos takes: cada take tem o seu quadro-chave e a sua narração, com a sua aprovação."
TAKE_NAO_PUBLICA = "O take não é publicado: o pacote e as métricas são do vídeo longo."


def e_o_longo(video: dict) -> bool:
    """O vídeo longo, o pai dos takes (o take também é do formato longo, mas é filho)."""
    return video.get("estilo") == "mapa" and video.get("formato") == "longo" and video.get("relacao") != "take"


def papel(video: dict, etapa: dict) -> str | None:
    """O que a aprovação desta etapa faz no vídeo longo: "roteiro_do_longo" cria os takes; "take_aprovado" fecha o take e
    passa para o seguinte (ou para a junção). None: a aprovação de sempre."""
    if video.get("relacao") == "take":
        return "take_aprovado" if etapa["chave"] == "ajustes" else None
    if etapa["chave"] == "roteiro" and e_o_longo(video):
        return "roteiro_do_longo"
    return None


def _etapa(con, video_id: int, numero: int) -> dict | None:
    e = con.execute("SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero = ?", (video_id, numero)).fetchone()
    return dict(e) if e else None


def depois_do_roteiro(etapas, con, video: dict) -> None:
    """O vídeo longo: o quadro-chave e a narração são dos takes; a montagem (a junção) espera o último take."""
    for numero in (7, 8):
        if (e := _etapa(con, video["id"], numero)) and e["estado"] != "concluida":
            etapas._mudar(con, e, "concluida", mensagem=FEITO_NOS_TAKES)


def filhos(con, video_id: int) -> list[dict]:
    return [dict(r) for r in con.execute("SELECT * FROM video WHERE pai_id = ? AND relacao = 'take'"
                                         " ORDER BY CAST(variante AS INTEGER)", (video_id,))]


def _embalagem(texto: str) -> str:
    m = re.search(r"^## Embalagem\s*$(.*?)(?=^## )", texto, re.M | re.S)
    return m.group(1).strip() if m else ""


def roteiro_do_take(titulo: str, embalagem: str, take: Take, total: int) -> str:
    """O roteiro.md do take: a embalagem do vídeo, as falas do take (uma por linha) e os capítulos dele, numa seção de
    notas (que não é fala)."""
    falas = "\n\n".join(take.falas)
    capitulos = "\n".join(f"- Capítulo {c.numero}: {c.nome} (começa na fala \"{c.falas[0][:70]}\")" for c in take.capitulos)
    return (f"# Roteiro: {titulo} (Take {take.numero} de {total})\n\n## Embalagem\n\n{embalagem}\n\n## Roteiro\n\n{falas}\n\n"
            f"## Notas do take (capítulos)\n\n{capitulos}\n")


def guardar_o_take(pasta_take: Path, take: Take, total: int) -> None:
    """O take.json: o que o quadro-chave do take precisa saber do vídeo longo, tirado do roteiro aprovado."""
    (pasta_take / DO_TAKE).write_text(json.dumps({"take": take.numero, "de": total, "capitulos": [
        {"numero": c.numero, "titulo": c.nome} for c in take.capitulos]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")


def do_projeto(pasta_take: Path) -> dict | None:
    """O que o painel põe no projeto do take (tarefa 100d): os capítulos, o fim limpo (menos no último take, que fecha o
    vídeo) e a câmera de entrada (a do take anterior; o Take 1 não tem). None: a pasta não tem o take.json."""
    try:
        dados = json.loads((pasta_take / DO_TAKE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    try:
        camera = json.loads((pasta_take / CAMERA_INICIAL).read_text(encoding="utf-8")).get("camera")
    except (OSError, ValueError):
        camera = None
    return {"take": dados["take"], "de": dados["de"], "capitulos": dados["capitulos"],
            "fim_limpo": dados["take"] < dados["de"], "camera_inicial": camera}


def nota_do_quadro_chave(take: dict) -> str:
    """O que o pedido do quadro-chave diz ao Claude sobre o take (vai no fim das regras de desenho)."""
    n, de = take["take"], take["de"]
    capitulos = "; ".join(f"Capítulo {c['numero']}: {c['titulo']}" for c in take["capitulos"])
    if take.get("camera_inicial"):
        entrada = (f"A entrada: o take começa na câmera em que o Take {n - 1} parou ({take['camera_inicial']}, longitude, "
                   "latitude e zoom); o painel põe essa câmera no projeto, e o motor viaja dela até a câmera da S01, sem "
                   "pulo. Ponha na S01 a câmera do assunto da primeira fala, sem globo, e não repita o título da abertura: "
                   "a história continua.")
    else:
        entrada = ("A entrada é a abertura do vídeo longo: o gancho na tela já na primeira palavra, junto do lugar no mapa, "
                   "e pode começar no globo.")
    if take.get("fim_limpo"):
        fim = (f"O fim: o take termina limpo (o painel tira tudo da tela nos últimos instantes) e o Take {n + 1} começa na "
               "câmera da sua última cena. Não ponha fecho, resposta final nem pergunta para os comentários neste take: a "
               "última cena só segue a história.")
    else:
        fim = ("O fim: este é o último take e ele fecha o vídeo, como diz o fechamento do vídeo longo (a resposta à pergunta "
               "do título, o like falado e a última cena limpa).")
    return (f"\n- Este vídeo é o Take {n} de {de} do vídeo longo deitado (1920x1080), no Atlas 2.0. O roteiro.md tem só as "
            "falas deste take; o roteiro inteiro está em ../../roteiro.md, para você saber o que veio antes e o que vem "
            "depois. Valem as regras do formato deitado da referência (as posições em 1920x1080 e a foto em \"tela_cheia\", "
            "alternando com o mapa). No take:\n"
            f"  - Os capítulos ({capitulos}): escreva no projeto \"capitulos\": [{{\"em\": \"S01\"}}, ...], um por "
            "capítulo deste take, na ordem, com o \"em\" na cena (ou na palavra, \"S04:mar\") em que ele começa, como as "
            "Notas do take no roteiro.md mostram. O painel põe o número e o nome, e o motor mostra o título do capítulo no "
            "alto, à esquerda, por uns 4 segundos: deixe esse canto livre nesse instante. No Take 1, o Capítulo 1 entra "
            "depois do gancho, quando o título da abertura já saiu.\n"
            f"  - {entrada}\n"
            f"  - {fim}\n"
            "  - O vídeo longo não tem laço (a regra do laço é do Short). O like do meio, sem fala, só no Take 1; nos outros "
            "takes, só o like falado, se o roteiro do take tiver a frase.")


def criar(etapas, video: dict, pasta: Path) -> list[int]:
    """Os takes do vídeo longo, a partir do roteiro aprovado: um vídeo filho por take, numa pasta dentro do vídeo
    (takes/01...), com o mesmo número dele. Só o Take 1 começa; os outros esperam o anterior ser aprovado. Se os takes
    já existem (o roteiro foi aprovado de novo), ficam como estão e o CONTEXTO.md avisa."""
    from servidor.estudio import criar_com_manifesto
    texto = (pasta / "roteiro.md").read_text(encoding="utf-8")
    partes = dividir(texto)
    with etapas.ctx.banco.conexao() as con:
        if filhos(con, video["id"]):
            contexto.anexar(pasta, "O roteiro foi aprovado de novo, mas os takes já existem: eles ficam como estão. Para mudar "
                                   "um take, peça o ajuste nele.")
            return []
    criados = []
    for take in partes:
        pasta_take = pasta / PASTA / f"{take.numero:02d}"
        titulo = f"{video['titulo']} (Take {take.numero})"
        with etapas.ctx.banco.conexao() as con:
            cur = con.execute("INSERT INTO video (canal_id, numero, titulo, pasta, jeito, pai_id, relacao, variante,"
                              " formato_proprio, tema_proprio) VALUES (?, ?, ?, ?, 'pauta', ?, 'take', ?, 'longo', 'atlas2')",
                              (video["canal_id"], video["numero"], titulo, str(pasta_take), video["id"], str(take.numero)))
            take_id = cur.lastrowid

            def preencher(d: Path, take=take, titulo=titulo):
                (d / "roteiro.md").write_text(roteiro_do_take(video["titulo"], _embalagem(texto), take, len(partes)),
                                              encoding="utf-8")
                guardar_o_take(d, take, len(partes))
                if (pasta / "pauta.md").exists():
                    shutil.copy2(pasta / "pauta.md", d / "pauta.md")
                (d / contexto.ARQUIVO).write_text(
                    f"# {titulo}\n\nTake {take.numero} de {len(partes)} do vídeo longo {video['numero']:02d} "
                    f"(\"{video['titulo']}\"), deitado, no Atlas 2.0. O roteiro inteiro está em ../../roteiro.md; o deste "
                    "take, em roteiro.md. O take passa pela aprovação do Wedson antes do seguinte, e no fim o painel junta "
                    "os takes num vídeo só.\n\n## Registro\n\n", encoding="utf-8")

            criar_com_manifesto(pasta_take, "video.json", {"id": take_id, "tipo": "video", "numero": video["numero"],
                                                           "titulo": titulo, "jeito": "pauta", "take": take.numero},
                                depois=preencher)
            etapas.criar_do_video(con, take_id, "pauta")
            etapas._mudar(con, _etapa(con, take_id, 6), "concluida",
                          mensagem="O roteiro do take vem do roteiro aprovado do vídeo longo.")
            if take.numero == 1:
                etapas._mudar(con, _etapa(con, take_id, 7), "pronta")
            criados.append(take_id)
    contexto.anexar(pasta, f"Roteiro aprovado: {len(partes)} takes criados em {PASTA}/. O Take 1 começa; cada take aprovado "
                           "libera o seguinte, e o último libera a junção.")
    if criados:
        with etapas.ctx.banco.conexao() as con:
            primeiro = _etapa(con, criados[0], 7)
        etapas._rodar_a_seguinte(primeiro, video)
    return criados


def camera_final(pasta_take: Path) -> list[float] | None:
    """A câmera em que o take termina: a da última cena com câmera no projeto."""
    try:
        projeto = json.loads((pasta_take / "projeto.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    for cena in reversed(projeto.get("cenas") or []):
        if cena.get("camera"):
            return [float(x) for x in cena["camera"][:3]]
    return None


def fechar_take(etapas, con, video: dict) -> None:
    """O take aprovado não tem pacote nem métricas (o vídeo publicado é o longo)."""
    for numero in (11, 12):
        if (e := _etapa(con, video["id"], numero)) and e["estado"] != "concluida":
            etapas._mudar(con, e, "concluida", mensagem=TAKE_NAO_PUBLICA)


def falta_aprovar(con, video_id: int) -> list[str]:
    """Os takes do vídeo longo que ainda não foram aprovados ("Take 3"), na ordem."""
    irmaos = filhos(con, video_id)
    if not irmaos:
        return ["os takes (aprove antes o roteiro do vídeo longo)"]
    return [f"Take {f['variante']}" for f in irmaos
            if (e := _etapa(con, f["id"], 10)) is None or e["estado"] != "concluida"]


def seguinte(etapas, video: dict) -> None:
    """Depois do take aprovado: o take seguinte começa, na câmera em que este parou; com todos os takes aprovados, a
    junção. O take aprovado de novo (depois de um ajuste) não refaz o seguinte, que já foi feito: a câmera nova fica
    anotada para o próximo ajuste dele, e a junção roda outra vez (a emenda que aparecer vai para o Wedson ver)."""
    rodar = []
    with etapas.ctx.banco.conexao() as con:
        irmaos = filhos(con, video["pai_id"])
        proximo = next((f for f in irmaos if int(f["variante"]) == int(video["variante"]) + 1), None)
        if proximo:
            camera = camera_final(Path(video["pasta"]))
            if camera:
                (Path(proximo["pasta"]) / CAMERA_INICIAL).write_text(json.dumps({"camera": camera}), encoding="utf-8")
            etapa = _etapa(con, proximo["id"], 7)
            if etapa and etapa["estado"] == "bloqueada":
                etapas._mudar(con, etapa, "pronta")
                rodar.append(etapa)
                contexto.anexar(Path(proximo["pasta"]),
                                f"Take {video['variante']} aprovado: este take começa na câmera em que ele parou.")
        juncao = _etapa(con, video["pai_id"], 9)
        if juncao and juncao["estado"] not in ("na_fila", "rodando") and not falta_aprovar(con, video["pai_id"]):
            etapas._invalidar_seguintes(con, [dict(s) for s in con.execute(
                "SELECT * FROM etapa WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero > 9", (video["pai_id"],))])
            etapas._mudar(con, juncao, "pronta")
            rodar.append(juncao)
    for etapa in rodar:
        etapas._rodar_a_seguinte(etapa, video)


# ------------------------------------------------------------------------------------------- o vídeo longo, juntado
def _tempo(s: float) -> str:
    s = int(round(s))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def da_juncao(pasta: Path) -> dict:
    """O que a junção mediu: o arquivo, a duração, os quadros por segundo, onde começa cada take e os capítulos."""
    try:
        dados = json.loads((pasta / JUNCAO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def onde_esta_cada_take(pasta: Path) -> str:
    """"Take 1 de 00:00 a 03:05; Take 2 de 03:05 a 06:10..." (vazio antes da junção)."""
    return "; ".join(f"Take {int(t['take'])} de {_tempo(t['comeca'])} a {_tempo(t['comeca'] + t['duracao'])}"
                     for t in da_juncao(pasta).get("takes") or [])


def avisos_da_juncao(pasta: Path) -> list[str]:
    """A emenda que aparece (destoa dos quadros vizinhos), com o tempo e os takes, e o que o YouTube não aceita nos
    capítulos. Vazio: tudo liso."""
    juncao = da_juncao(pasta)
    partes = juncao.get("takes") or []
    try:
        emendas = json.loads((pasta / EMENDAS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        emendas = []
    avisos = []
    for e in emendas if isinstance(emendas, list) else []:
        if e.get("lisa", True):
            continue
        j = next((k for k, p in enumerate(partes) if k and abs(p["comeca"] - e["segundos"]) < 0.5), None)
        entre = f" (entre o Take {int(partes[j - 1]['take'])} e o Take {int(partes[j]['take'])})" if j else ""
        avisos.append(f"a emenda em {_tempo(e['segundos'])}{entre} aparece: a imagem muda {e['salto']:g} de um quadro para "
                      f"o outro, e nos quadros vizinhos {e['vizinhos']:g}")
    return avisos + [f"nos capítulos, {a}" for a in juncao.get("avisos") or []]


def capitulos_para_a_descricao(pasta: Path) -> str:
    """Os capítulos com os tempos medidos no vídeo inteiro, um por linha ("00:00 Nome"), para a descrição."""
    return "\n".join(f"{c['tempo']} {c['titulo']}" for c in da_juncao(pasta).get("capitulos") or [] if c.get("tempo"))


def pastas_com_projeto(pasta: Path) -> list[Path]:
    """As pastas com o projeto do mapa: a do vídeo, ou, no vídeo longo, as dos takes."""
    if (pasta / "projeto.json").exists() or not (pasta / PASTA).is_dir():
        return [pasta]
    return [d for d in sorted((pasta / PASTA).iterdir()) if (d / "projeto.json").exists()]


def onde_da_capa(pasta: Path, ref: str) -> tuple[Path, str]:
    """A pasta e a cena da base da capa. No vídeo longo, "T2:S05" é a cena S05 do Take 2 (sem o take, o Take 1)."""
    if (pasta / "projeto.json").exists() or not (pasta / PASTA).is_dir():
        return pasta, ref
    m = CAPA_DO_TAKE.match(str(ref))
    if m and (pasta / PASTA / f"{int(m.group(1)):02d}").is_dir():
        return pasta / PASTA / f"{int(m.group(1)):02d}", m.group(2)
    com_projeto = pastas_com_projeto(pasta)
    return (com_projeto[0] if com_projeto else pasta / PASTA / "01"), ref
