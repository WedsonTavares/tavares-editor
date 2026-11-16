"""O canal em inglês e a versão em inglês do vídeo (tarefa 119, pedido do Wedson em 16/11).

O mesmo vídeo em dois canais: o brasileiro e o irmão americano. O vídeo nasce no canal brasileiro, como sempre; aprovado
o vídeo final, "Fazer a versão em inglês" cria o vídeo no canal irmão, com o mesmo material (as mídias por link físico no
disco, sem copiar; os JSON copiados, para a versão nunca escrever no original) e a decupagem do original guardada ao lado.

A 7M da versão é a adaptação, e não a tradução: o roteirista americano escreve a fala e os cartões de cada trecho (a mesma
imagem, a cultura, as piadas e as medidas de lá), o revisor americano aponta, numa conversa à parte, o que soa traduzido,
o VoiceStudio narra cada trecho em inglês com a voz do canal irmão e transcreve em inglês (a legenda), e o painel monta a
decupagem em inglês: o trecho toca a narração nova, e o que está por cima acompanha o tempo novo.

Nada aqui muda o vídeo brasileiro nem os canais sem irmão: o código de sempre só desvia quando o vídeo é a versão
(`relacao = 'idioma'`). Por ora, só o vídeo feito com o meu material (o vídeo de pauta depende do motor do mapa
transcrever em inglês).
"""
import json
import os
import shutil
import threading
from pathlib import Path

from servidor import contexto, material, mensagens, roteiro_de_edicao, seo

IDIOMA = "en"
RELACAO = "idioma"
VARIANTE = "en"
ARQUIVO = "versao-em-ingles.json"                 # o que o roteirista americano escreveu
REVISAO = "revisao-americana.json"                # o que o revisor americano apontou
ORIGINAL = "roteiro-de-edicao-do-original.json"   # a decupagem do vídeo brasileiro, guardada ao lado
LADO_A_LADO = "versao-em-ingles.md"               # o original, o inglês, o que diz em português e por quê
NARRADAS = "narracao-em-ingles.json"              # a fala de cada áudio narrado: a correção que não muda a fala não narra de novo
AUDIO = "audios/en-{}.wav"                        # a narração de cada trecho, dentro do material da versão
RODADAS_DA_REVISAO = 2                            # quantas vezes o que o revisor apontou volta para o roteirista
# a régua americana (16/11, os Shorts de GTA narrados mais vistos, do Sernando: 15 a 43 milhões de views): a fala corre a
# ~197 palavras por minuto e o respiro entre as frases fica em ~0,08 s (0,26 s no p75). A narração de cada trecho começa
# 0,05 s antes da primeira palavra e termina 0,12 s depois da última: entre dois trechos, uns 0,17 s.
MARGEM_ANTES, MARGEM_DEPOIS = 0.05, 0.12
PALAVRAS_POR_SEGUNDO = 3.3
LIMITE_DO_ITEM = {"zoom": 10.0, "textos": 15.0, "emojis": 15.0}
FOLGA = roteiro_de_edicao.FOLGA
_CRIANDO: set[int] = set()  # dois cliques ao mesmo tempo não criam duas versões
_TRAVA = threading.Lock()
PEDIDOS = Path(__file__).resolve().parent / "pedidos"


class VersaoInvalida(Exception):
    pass


class CanalRecusado(Exception):
    def __init__(self, mensagem: str, status: int = 409):
        super().__init__(mensagem)
        self.mensagem, self.status = mensagem, status


def e_versao(video: dict) -> bool:
    return video.get("relacao") == RELACAO


# ------------------------------------------------------------------ o canal irmão

def canal_em_ingles(con, canal_id: int) -> dict | None:
    """O canal irmão em inglês deste canal, ou None."""
    linha = con.execute("SELECT * FROM canal WHERE irmao_id = ? AND idioma = ? ORDER BY id LIMIT 1", (canal_id, IDIOMA)).fetchone()
    return dict(linha) if linha else None


def canal_brasileiro(con, canal_id: int) -> dict | None:
    """O canal brasileiro de que este é o irmão em inglês, ou None (este não é um canal em inglês)."""
    linha = con.execute("SELECT b.* FROM canal c JOIN canal b ON b.id = c.irmao_id WHERE c.id = ? AND c.idioma = ?",
                        (canal_id, IDIOMA)).fetchone()
    return dict(linha) if linha else None


def criar_canal_em_ingles(con, canal_id: int, nome: str, voz: dict) -> tuple[int, int, Path]:
    """O irmão no mesmo nicho, com o formato, o estilo, o canal modelo e o visual do brasileiro, o idioma "en" e o
    apontador para o brasileiro. A voz é a do VoiceStudio que fala inglês. O canal brasileiro não muda."""
    from servidor.estudio import novo_canal
    canal = con.execute("SELECT c.*, n.pasta AS nicho_pasta FROM canal c JOIN nicho n ON n.id = c.nicho_id WHERE c.id = ?",
                        (canal_id,)).fetchone()
    if not canal:
        raise CanalRecusado("Canal não encontrado.", 404)
    if canal["idioma"] == IDIOMA:
        raise CanalRecusado("Este já é o canal em inglês: o irmão sai do canal brasileiro.")
    if (irmao := canal_em_ingles(con, canal_id)):
        raise CanalRecusado(f"Este canal já tem o irmão em inglês: {irmao['numero']:02d} - {irmao['nome']}.")
    novo_id, numero, pasta = novo_canal(con, canal["nicho_id"], Path(canal["nicho_pasta"]), {
        "nome": nome, "canal_modelo": canal["canal_modelo"], "formato": canal["formato"], "estilo": canal["estilo"],
        "voz": voz, "tipo_imagem": canal["tipo_imagem"]})
    con.execute("UPDATE canal SET idioma = ?, irmao_id = ?, tema_mapa = ?, duracao_short = ?, historia = ? WHERE id = ?",
                (IDIOMA, canal_id, canal["tema_mapa"], canal["duracao_short"], canal["historia"], novo_id))
    contexto.anexar(pasta, f"Canal americano, irmão do {canal['numero']:02d} - {canal['nome']} (tarefa 119). Os vídeos nascem "
                           "lá e chegam aqui como a versão em inglês: as mesmas imagens e a mesma edição, com a fala e os "
                           "cartões adaptados para o público dos EUA (a cultura, as piadas, as referências e as medidas de lá).")
    return novo_id, numero, pasta


# ------------------------------------------------------------------ a versão do vídeo

def versao_do_video(con, video_id: int) -> dict | None:
    linha = con.execute("SELECT id, numero, titulo, pasta, canal_id FROM video WHERE pai_id = ? AND relacao = ?",
                        (video_id, RELACAO)).fetchone()
    return dict(linha) if linha else None


def por_que_nao_da(etapas, video: dict) -> str | None:
    """O motivo de não poder fazer a versão em inglês agora, ou None."""
    if e_versao(video):
        return "Esta já é a versão em inglês: ela sai do vídeo brasileiro."
    if video.get("relacao") == "gancho":
        return "A versão em inglês sai do vídeo original, e não das versões de gancho."
    if video.get("jeito") != "material":
        return ("Por enquanto, a versão em inglês é do vídeo feito com o seu material. A do vídeo de pauta (o mapa e o "
                "documentário) chega quando um canal desses pedir.")
    if video["id"] in _CRIANDO:
        return "A versão em inglês deste vídeo está sendo criada."
    final = next((e for e in etapas.do_video(video["id"]) if e["chave"] == "ajustes"), None)
    if not final or final["estado"] != "concluida":
        return "A versão em inglês sai do vídeo final aprovado (etapa 10): aprove o vídeo antes."
    with etapas.ctx.banco.conexao() as con:
        if (feita := versao_do_video(con, video["id"])):
            return f"A versão em inglês deste vídeo já foi criada (o vídeo {feita['numero']:02d} do canal irmão)."
        if not canal_em_ingles(con, video["canal_id"]):
            return "Este canal ainda não tem o irmão em inglês: crie o canal em inglês na página do canal."
    return None


def comecar(etapas, video: dict) -> str | None:
    """Confere e cria a versão em segundo plano (os links do material não prendem a tela). Devolve o motivo de não poder,
    ou None se começou."""
    with _TRAVA:
        if (motivo := por_que_nao_da(etapas, video)):
            return motivo
        _CRIANDO.add(video["id"])

    def criar_() -> None:
        try:
            criar(etapas, video)
        finally:
            _CRIANDO.discard(video["id"])
    threading.Thread(target=criar_, daemon=True, name=f"versao-em-ingles-{video['id']}").start()
    return None


def criar(etapas, video: dict) -> int:
    """O vídeo no canal irmão: a 6M feita (o material é o do original), o material levado e a 7M na fila. Se levar o
    material falhar, a 7M fica com o erro (nada some calado). Nada é escrito na pasta do vídeo brasileiro."""
    from servidor.estudio import novo_video
    pasta = Path(video["pasta"])
    with etapas.ctx.banco.conexao() as con:
        irmao = canal_em_ingles(con, video["canal_id"])
        novo_id, numero, pasta_nova = novo_video(con, irmao["id"], Path(irmao["pasta"]), video["titulo"], "material")
        con.execute("UPDATE video SET formato_proprio = ?, pai_id = ?, relacao = ?, variante = ? WHERE id = ?",
                    (video.get("formato_proprio"), video["id"], RELACAO, VARIANTE, novo_id))
        etapas.criar_do_video(con, novo_id, "material")
        etapas.dar_por_feitas(con, novo_id, 6)
        decupagem = etapas._etapa_do_video(con, novo_id, "decupagem")
    try:
        levar_o_material(material.pasta_do_material(pasta), pasta_nova / material.PASTA)
        shutil.copy2(pasta / roteiro_de_edicao.ARQUIVO, pasta_nova / ORIGINAL)
    except OSError as e:
        etapas.falhar(decupagem["id"], f"Não consegui levar o material do vídeo de origem para a versão em inglês ({e}). "
                                       "Apague esta versão e crie de novo.")
        return novo_id
    contexto.anexar(pasta_nova, f"Versão em inglês do vídeo {video['numero']:02d} ({video['titulo']}) do canal {video['canal_nome']} "
                                f"(tarefa 119). O material é o mesmo; a decupagem do original está em {ORIGINAL}. Tudo o que se "
                                "fala e se escreve na tela é em inglês americano, para o público dos EUA. A fala vem da "
                                "narração em inglês: para mudar o que a voz diz, peça correção na 7M, que narra de novo.")
    etapas.rodar(decupagem["id"])
    return novo_id


def levar_o_material(origem: Path, destino: Path) -> None:
    """O que está nas pastas de mídia (gravacoes, audios, fotos, musicas e outros) por link físico: o mesmo arquivo no
    disco, sem ocupar espaço de novo (se o disco não deixar, copia). O painel nunca escreve por cima delas: o que chega
    ganha um nome livre. O resto é copiado (o inventário, as transcrições, as opções, as folhas da gameplay): o painel
    reescreve esses arquivos no lugar, e escrever na versão não pode mudar o original."""
    for arquivo in sorted(p for p in origem.rglob("*") if p.is_file()):
        relativo = arquivo.relative_to(origem)
        alvo = destino / relativo
        alvo.parent.mkdir(parents=True, exist_ok=True)
        if alvo.exists():
            continue
        if relativo.parts[0] in material.TIPOS and len(relativo.parts) > 1:
            try:
                os.link(arquivo, alvo)
                continue
            except OSError:
                pass  # outro disco, ou um sistema de arquivos sem link físico: copia
        shutil.copy2(arquivo, alvo)
    for tipo in material.TIPOS:  # as pastas vazias também (a 6M e a tela contam com elas)
        (destino / tipo).mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------ a adaptação, peça por peça

def falas_do_original(pasta: Path, original: dict) -> list[dict]:
    """Cada trecho do original: o id, o que a voz diz em português (da transcrição da 6M) e quantos cartões tem."""
    roteiro = roteiro_de_edicao.RoteiroDeEdicao.model_validate(original)
    return [{"id": t.id, "tipo": t.tipo, "duracao": t.duracao, "textos": len(t.textos),
             "fala": " ".join(p["palavra"] for p in roteiro_de_edicao.palavras_do_trecho(pasta, t)).strip()}
            for t in roteiro.trechos]


def trechos_com_fala_no_video(original: dict, falas: dict[str, str]) -> list[str]:
    """Os trechos cuja fala está gravada num vídeo (a câmera, ou a gameplay com o microfone): a voz em inglês não casa
    com a boca, então esses trechos não têm versão."""
    return [t["id"] for t in original["trechos"]
            if Path(t["arquivo"]).suffix.lower() in material.EXTENSOES["gravacoes"] and (falas.get(t["id"]) or "").strip()]


def conferir_versao(falas: list[dict], dados: dict) -> dict:
    """A resposta do roteirista: um trecho para cada trecho do original, na ordem; fala onde o original fala (e só lá) e
    os cartões todos, na mesma ordem. VersaoInvalida com o motivo."""
    if not isinstance(dados, dict) or not isinstance(dados.get("trechos"), list):
        raise VersaoInvalida('falta a lista "trechos", um para cada trecho do original')
    if not str(dados.get("titulo") or "").strip():
        raise VersaoInvalida('falta o "titulo" em inglês')
    por_id = {str(t.get("id")): t for t in dados["trechos"] if isinstance(t, dict)}
    for f in falas:
        t = por_id.get(f["id"])
        if t is None:
            raise VersaoInvalida(f"faltou o trecho {f['id']}: a versão tem um trecho para cada trecho do original")
        fala = str(t.get("fala") or "").strip()
        if f["fala"] and not fala:
            raise VersaoInvalida(f"o trecho {f['id']} tem fala no original e ficou sem fala em inglês")
        if not f["fala"] and fala:
            raise VersaoInvalida(f"o trecho {f['id']} não tem fala no original (é imagem sem voz): deixe a fala vazia")
        textos = t.get("textos") or []
        if len(textos) != f["textos"] or any(not str((x or {}).get("texto") or "").strip() for x in textos):
            raise VersaoInvalida(f"o trecho {f['id']} tem {f['textos']} cartão(ões) no original e {len(textos)} na versão: "
                                 "os cartões vão todos, na mesma ordem, cada um com o texto em inglês")
    ids = [f["id"] for f in falas]
    return {**dados, "trechos": [por_id[i] for i in ids]}


def _escalar(item: dict, k: float, novo: float, limite: float | None) -> dict:
    item = dict(item)
    if "em" in item:
        item["em"] = round(float(item["em"]) * k, 3)
    if "dur" in item:
        dur = round(float(item["dur"]) * k, 3)
        if limite:
            dur = min(dur, limite)
        if item.get("em", 0) + dur > novo + FOLGA:
            dur = round(max(0.05, novo - item.get("em", 0)), 3)
        item["dur"] = dur
    return item


def roteiro_em_ingles(original: dict, versao: dict, audios: dict[str, tuple[str, float, float]],
                      duracoes: dict[str, float]) -> dict:
    """A decupagem em inglês: o trecho narrado toca a narração nova (arquivo, início e fim), e o que está por cima (as
    cenas de apoio, o zoom, os cartões, os emojis e os sons) estica ou encolhe na mesma proporção. A cena de apoio em
    vídeo que passaria do fim do arquivo começa antes. Os cartões levam o texto em inglês. Saem o corte vertical, os
    cortes do original (eram da gravação em português) e o nome do MP4 (o painel põe)."""
    textos = {t["id"]: t.get("textos") or [] for t in versao["trechos"]}
    trechos = []
    for t in original["trechos"]:
        t = json.loads(json.dumps(t))  # cópia funda: o original não muda
        if t["id"] in audios:
            antes = roteiro_de_edicao.Trecho.model_validate(t).duracao
            arquivo, inicio, fim = audios[t["id"]]
            novo = round(fim - inicio, 3)
            k = novo / antes if antes > 0 else 1.0
            t.update(arquivo=arquivo, inicio=round(inicio, 3), fim=round(fim, 3))
            for nome in ("zoom", "apoio", "textos", "emojis"):
                if t.get(nome):
                    t[nome] = [_escalar(i, k, novo, LIMITE_DO_ITEM.get(nome)) for i in t[nome]]
            if t.get("sons"):
                t["sons"] = [{**s, "em": round(min(float(s["em"]) * k, novo), 3)} for s in t["sons"]]
            for apoio in t.get("apoio") or []:
                total = duracoes.get(apoio["arquivo"])
                if total and apoio.get("inicio", 0) + apoio["dur"] > total:
                    apoio["inicio"] = round(max(0.0, total - apoio["dur"]), 3)
                    apoio["dur"] = round(min(apoio["dur"], total), 3)
        for cartao, ingles in zip(t.get("textos") or [], textos.get(t["id"], [])):
            cartao["texto"] = str(ingles["texto"]).strip()
            if str(ingles.get("destaque") or "").strip():
                cartao["destaque"] = str(ingles["destaque"]).strip()
            else:
                cartao.pop("destaque", None)
        trechos.append(t)
    roteiro = {k: v for k, v in original.items() if k not in ("verticais", "cortes", "arquivo_saida", "trechos")}
    return {**roteiro, "titulo": str(versao["titulo"]).strip(), "trechos": trechos}


def lado_a_lado(falas: list[dict], versao: dict, pontos: list[dict], original: dict) -> list[dict]:
    """O que a tela e a Conversa mostram, trecho a trecho: o original, o inglês, o que diz em português e por quê."""
    cartoes = {t["id"]: [c["texto"] for c in t.get("textos") or []] for t in original["trechos"]}
    por_id = {t["id"]: t for t in versao.get("trechos") or []}
    linhas = []
    for f in falas:
        t = por_id.get(f["id"], {})
        linhas.append({"id": f["id"], "original": f["fala"], "fala": str(t.get("fala") or "").strip(),
                       "em_portugues": str(t.get("em_portugues") or "").strip(), "por_que": str(t.get("por_que") or "").strip(),
                       "cartoes": [{"original": o, "ingles": str(i.get("texto") or "")}
                                   for o, i in zip(cartoes.get(f["id"], []), t.get("textos") or [])]})
    return linhas


def lado_a_lado_em_texto(linhas: list[dict], pontos: list[dict]) -> str:
    partes = ["Versão em inglês, trecho a trecho (o original, o inglês, o que diz em português e por que mudou):"]
    for l in linhas:
        if not l["original"] and not l["fala"] and not l["cartoes"]:
            continue
        partes.append(f"\n{l['id']}")
        if l["original"]:
            partes.append(f"- Original: {l['original']}")
        if l["fala"]:
            partes.append(f"- Inglês: {l['fala']}")
        if l["em_portugues"]:
            partes.append(f"- Em português: {l['em_portugues']}")
        if l["por_que"]:
            partes.append(f"- Por quê: {l['por_que']}")
        for c in l["cartoes"]:
            partes.append(f"- Cartão: {c['original']} → {c['ingles']}")
    if pontos:
        partes.append("\nO que o revisor americano deixou em aberto:")
        partes += [f"- {p.get('trecho') or ''}: {p.get('problema') or ''}" + (f" (sugestão: {p['sugestao']})" if p.get("sugestao") else "")
                   for p in pontos]
    return "\n".join(partes)


def _ler_json(arquivo: Path) -> dict | None:
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


def pontos_em_aberto(pasta: Path) -> list[dict]:
    revisao = _ler_json(pasta / REVISAO) or {}
    if revisao.get("aprovado") is not False:
        return []
    return [p for p in revisao.get("pontos") or [] if isinstance(p, dict)]


def para_a_tela(pasta: Path) -> tuple[list[dict], list[dict]]:
    """O lado a lado e os pontos em aberto da versão (vazios antes da adaptação)."""
    original, versao = _ler_json(pasta / ORIGINAL), _ler_json(pasta / ARQUIVO)
    if not original or not versao:
        return [], []
    try:
        falas = falas_do_original(pasta, original)
    except ValueError:
        return [], []
    return lado_a_lado(falas, versao, [], original), pontos_em_aberto(pasta)


# ------------------------------------------------------------------ a 7M da versão: a adaptação

CORRIGIR_A_RESPOSTA = ("O versao-em-ingles.json não serve assim: {motivo}. Corrija o arquivo, no mesmo formato do pedido, e "
                       "mude só o que precisa para resolver isso.")
CORRIGIR_PELA_REVISAO = (
    "Outro roteirista americano, que leu só a sua versão, sem o original, apontou o que soa estranho para o público dos "
    "EUA:\n{pontos}\n\nCorrija o versao-em-ingles.json: resolva cada ponto (a sugestão dele é uma ideia, não uma ordem; "
    "o que vale é soar como um americano falando), mantenha o resto, o formato e o tempo de cada trecho, passe de novo o "
    "que mudar pela skill humanizer e atualize o \"em_portugues\" e o \"por_que\" dos trechos que mudarem.")


def _no_pedido(original: dict, falas: list[dict]) -> str:
    """Os trechos do original para o pedido: a fala em português, o tempo, quantas palavras cabem e o que está na tela."""
    por_id = {t["id"]: t for t in original["trechos"]}
    linhas = []
    for f in falas:
        t = por_id[f["id"]]
        cabe = max(1, round(f["duracao"] * PALAVRAS_POR_SEGUNDO))
        tipo = {"audio": "narração", "video": "gravação", "foto": "foto"}[f["tipo"]]
        cabeca = (f"{f['id']} ({tipo}, {f['duracao']:.1f} s; em inglês cabem umas {cabe} palavras): \"{f['fala']}\"" if f["fala"]
                  else f"{f['id']} ({tipo}, {f['duracao']:.1f} s, sem fala)")
        tela = [f"cena de apoio {a['arquivo']}" for a in t.get("apoio") or []]
        tela += [f"cartão \"{c['texto']}\"" + (f" (destaque \"{c['destaque']}\")" if c.get("destaque") else "") + f" aos {c['em']} s"
                 for c in t.get("textos") or []]
        tela += [f"emoji {e.get('emoji') or e.get('arquivo')}" for e in t.get("emojis") or []]
        linhas.append(cabeca + (f"\n  na tela: {'; '.join(tela)}" if tela else "") +
                      (f"\n  por que o trecho está no vídeo: {t['motivo']}" if t.get("motivo") else ""))
    return "\n".join(linhas)


def pedido_do_roteirista(etapas, etapa: dict, video: dict, pai: dict, falas: list[dict], original: dict) -> str:
    comentario = ""
    if etapa["comentario"]:
        comentario = (f"\nA versão anterior está em {ARQUIVO}, nesta pasta. {video['perfil_nome']} pediu esta mudança: "
                      f"{etapa['comentario']}\nEdite esse arquivo: mude só o que foi pedido e mantenha o resto.\n")
    duracao = sum(f["duracao"] for f in falas)
    return (PEDIDOS / "versao-em-ingles.md").read_text(encoding="utf-8").format(
        quem=video["perfil_nome"], canal=pai["canal_nome"], canal_ingles=video["canal_nome"], nicho=video.get("nicho_nome") or "",
        titulo=pai["titulo"], formato=video["formato"].capitalize(), duracao=f"{duracao:.0f}",
        contexto_canal=etapas._contexto_do_canal(pai), comentario=comentario, trechos=_no_pedido(original, falas),
        palavras_por_segundo=str(PALAVRAS_POR_SEGUNDO).replace(".", ","), arquivo=ARQUIVO)


def pedido_do_revisor(video: dict, falas: list[dict]) -> str:
    ids = ", ".join(f["id"] for f in falas if f["fala"])
    return (PEDIDOS / "revisor-americano.md").read_text(encoding="utf-8").format(
        canal_ingles=video["canal_nome"], nicho=video.get("nicho_nome") or "", arquivo=ARQUIVO, revisao=REVISAO, ids=ids)


def _conferida(etapas, video: dict, pasta: Path, falas: list[dict], sessao: str | None, registrar) -> tuple[dict, str | None]:
    """A resposta do roteirista conferida; fora do combinado, volta uma vez para ele, na mesma conversa."""
    from servidor.claude import PedidoClaude
    from servidor.etapas import FERRAMENTAS_DE_TEXTO, FalhaDaEtapa
    dados = _ler_json(pasta / ARQUIVO) or {}
    if dados.get("serve") is False:
        return dados, sessao
    try:
        return conferir_versao(falas, dados), sessao
    except VersaoInvalida as e:
        registrar(f"A versão em inglês veio fora do combinado ({e}). Pedindo a correção, na mesma conversa...")
        de_novo = etapas.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=CORRIGIR_A_RESPOSTA.format(motivo=e),
                                                       ferramentas=FERRAMENTAS_DE_TEXTO, sessao=sessao), video["perfil_id"], registrar)
        if not de_novo.ok:
            raise FalhaDaEtapa(de_novo.mensagem or "O Claude terminou com erro ao corrigir a versão em inglês.") from e
    try:
        return conferir_versao(falas, _ler_json(pasta / ARQUIVO) or {}), de_novo.sessao or sessao
    except VersaoInvalida as e:
        raise FalhaDaEtapa(f"A versão em inglês não serve: {e}. Rode de novo.") from e


def _revisar(etapas, video: dict, pasta: Path, falas: list[dict], dados: dict, sessao: str | None,
             registrar) -> tuple[dict, str | None, list[dict]]:
    """O revisor americano lê a versão numa conversa à parte (sem o original: ele lê como o público lê). O que ele
    apontar volta para o roteirista, até RODADAS_DA_REVISAO vezes; o que sobrar fica em aberto, para você ver."""
    from servidor.claude import PedidoClaude
    from servidor.etapas import FERRAMENTAS_DE_TEXTO, FalhaDaEtapa
    pontos: list[dict] = []
    for rodada in range(RODADAS_DA_REVISAO + 1):
        (pasta / REVISAO).unlink(missing_ok=True)
        registrar("O revisor americano está lendo a versão em inglês..." if rodada == 0 else
                  f"O revisor americano está lendo de novo ({rodada + 1}ª leitura)...")
        lida = etapas.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=pedido_do_revisor(video, falas),
                                                    ferramentas=FERRAMENTAS_DE_TEXTO), video["perfil_id"], registrar)
        revisao = _ler_json(pasta / REVISAO) if lida.ok else None
        if revisao is None:
            pontos = [{"trecho": "", "problema": "a revisão americana não rodou" + (f" ({lida.mensagem})" if lida.mensagem else ""),
                       "sugestao": ""}]
            (pasta / REVISAO).write_text(json.dumps({"aprovado": False, "pontos": pontos}, ensure_ascii=False), encoding="utf-8")
            return dados, sessao, pontos
        pontos = [p for p in revisao.get("pontos") or [] if isinstance(p, dict)]
        if revisao.get("aprovado") is True or not pontos:
            registrar("O revisor americano aprovou a versão.")
            return dados, sessao, []
        if rodada == RODADAS_DA_REVISAO:
            break
        registrar(f"O revisor americano apontou {len(pontos)} ponto(s); voltando ao roteirista, na mesma conversa...")
        lista = "\n".join(f"- {p.get('trecho') or ''}: {p.get('problema') or ''}" +
                          (f" (sugestão: {p['sugestao']})" if p.get("sugestao") else "") for p in pontos)
        corrigida = etapas.rodar_no_rodizio(PedidoClaude(pasta=pasta, texto=CORRIGIR_PELA_REVISAO.format(pontos=lista),
                                                         ferramentas=FERRAMENTAS_DE_TEXTO, sessao=sessao),
                                            video["perfil_id"], registrar)
        if not corrigida.ok:
            raise FalhaDaEtapa(corrigida.mensagem or "O Claude terminou com erro ao corrigir a versão em inglês.")
        dados, sessao = _conferida(etapas, video, pasta, falas, corrigida.sessao or sessao, registrar)
    return dados, sessao, pontos


def _narrar(etapas, video: dict, pasta: Path, dados: dict, registrar) -> tuple[dict, dict, dict]:
    """O VoiceStudio narra a fala de cada trecho com a voz do canal irmão, em inglês (a fala que não mudou não narra de
    novo), e a 6M mede e transcreve, em inglês, o que é novo. Devolve, de cada trecho, o áudio e o começo e o fim da fala
    (com a margem da régua americana), a duração de cada mídia e a fala de cada trecho."""
    from servidor.etapas import FalhaDaEtapa
    from servidor.voicestudio import VoiceStudioFechado
    vs = etapas.ctx.voicestudio
    voz = video["voz_id"]
    falas = {t["id"]: str(t.get("fala") or "").strip() for t in dados["trechos"] if str(t.get("fala") or "").strip()}
    narradas = _ler_json(pasta / NARRADAS) or {}
    pasta_dos_audios = pasta / material.PASTA / "audios"
    pasta_dos_audios.mkdir(parents=True, exist_ok=True)
    for velho in pasta_dos_audios.glob("en-*.wav"):  # o trecho que não fala mais em inglês
        if velho.stem[len("en-"):] not in falas:
            velho.unlink()
    try:
        for n, (tid, fala) in enumerate(falas.items(), start=1):
            arquivo = pasta / material.PASTA / AUDIO.format(tid)
            if arquivo.is_file() and narradas.get(tid) == {"voz": voz, "fala": fala}:
                continue
            registrar(f"Narrando em inglês {n}/{len(falas)}: {tid}")
            temporario = arquivo.with_suffix(".tmp")
            temporario.write_bytes(vs.sintetizar(voz, fala, IDIOMA))
            os.replace(temporario, arquivo)
            narradas[tid] = {"voz": voz, "fala": fala}
            (pasta / NARRADAS).write_text(json.dumps(narradas, ensure_ascii=False, indent=2), encoding="utf-8")
        medido = material.medir_e_transcrever(pasta, lambda wav: vs.transcrever_palavras(wav, idioma=IDIOMA), registrar)
    except VoiceStudioFechado as e:
        raise FalhaDaEtapa(f"{e.mensagem} É ele que narra e transcreve a versão em inglês. Depois rode de novo: o que já foi "
                           "narrado fica.") from e
    except material.MaterialRecusado as e:
        raise FalhaDaEtapa(str(e)) from e
    audios = {}
    for tid in falas:
        relativo = AUDIO.format(tid)
        total = float((medido.get(relativo) or {}).get("duracao") or 0)
        palavras = (_ler_json(material.arquivo_da_transcricao(pasta, relativo)) or {}).get("palavras") or []
        inicio, fim = ((max(0.0, float(palavras[0]["inicio"]) - MARGEM_ANTES), min(total, float(palavras[-1]["fim"]) + MARGEM_DEPOIS))
                       if palavras and total else (0.0, total))
        if fim - inicio <= 0.1:
            raise FalhaDaEtapa(f"A narração em inglês do {tid} saiu vazia. Ouça o áudio {relativo} e rode de novo.")
        audios[tid] = (relativo, round(inicio, 3), round(fim, 3))
    duracoes = {k: float(v["duracao"]) for k, v in medido.items() if v.get("duracao")}
    return audios, duracoes, falas


def executar_adaptacao(etapas, etapa: dict, video: dict, registrar) -> str | None:
    """A 7M da versão em inglês (no lugar da decupagem): o roteirista, a conferência, o humanizer, o revisor, a narração
    e a transcrição em inglês, a decupagem em inglês e o lado a lado. Espera a sua aprovação."""
    from servidor.etapas import FalhaDaEtapa, PrecisaOuvir
    pasta = Path(video["pasta"])
    original = _ler_json(pasta / ORIGINAL)
    if not original:
        raise FalhaDaEtapa(f"Falta a decupagem do vídeo de origem ({ORIGINAL}) na pasta da versão. Apague esta versão e crie de novo.")
    try:
        falas = falas_do_original(pasta, original)
    except ValueError as e:
        raise FalhaDaEtapa(f"A decupagem do vídeo de origem não abriu: {e}") from e
    if (no_video := trechos_com_fala_no_video(original, {f["id"]: f["fala"] for f in falas})):
        raise FalhaDaEtapa(f"O vídeo de origem tem fala gravada no próprio vídeo ({', '.join(no_video)}: a câmera, ou a gameplay "
                           "com o microfone), e a voz em inglês não casa com a boca. A versão em inglês serve para o vídeo "
                           "narrado por cima das imagens: grave a narração à parte, como áudio.")
    if not any(f["fala"] for f in falas):
        raise FalhaDaEtapa("O vídeo de origem não tem fala para adaptar.")
    with etapas.ctx.banco.conexao() as con:
        pai = etapas._video(con, video["pai_id"])
    antes = contexto.marca(pasta)
    resultado = etapas._rodar_claude(etapa, video, pedido_do_roteirista(etapas, etapa, video, pai, falas, original), registrar)
    etapas._exigir_contexto(pasta, antes, "a adaptação")
    dados, sessao = _conferida(etapas, video, pasta, falas, resultado.sessao, registrar)
    if dados.get("serve") is False:
        raise FalhaDaEtapa("O roteirista americano diz que este vídeo não serve para o público dos EUA: "
                           f"{str(dados.get('por_que_nao') or 'sem o motivo').strip()}. Se quiser fazer mesmo assim, peça "
                           "correção na 7M dizendo como adaptar.")
    sessao = etapas._garantir_humanizer(video, resultado, "a fala e os cartões em inglês (versao-em-ingles.json)", registrar) or sessao
    dados, sessao, pontos = _revisar(etapas, video, pasta, falas, dados, sessao, registrar)
    audios, duracoes, ditas = _narrar(etapas, video, pasta, dados, registrar)
    (pasta / roteiro_de_edicao.ARQUIVO).write_text(json.dumps(roteiro_em_ingles(original, dados, audios, duracoes),
                                                              ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        roteiro = roteiro_de_edicao.validar(pasta)
    except roteiro_de_edicao.RoteiroInvalido as e:
        raise FalhaDaEtapa(f"A decupagem em inglês não passou na conferência do motor: {e}") from e
    with etapas.ctx.banco.conexao() as con:  # o título de trabalho passa a ser o em inglês (o nome do MP4 vem dele)
        con.execute("UPDATE video SET titulo = ? WHERE id = ?", (" ".join(str(dados["titulo"]).split())[:120], video["id"]))
    linhas = lado_a_lado(falas, dados, pontos, original)
    texto = lado_a_lado_em_texto(linhas, pontos)
    (pasta / LADO_A_LADO).write_text(texto + "\n", encoding="utf-8")
    mensagens.acrescentar(pasta, "painel", texto, etapa=etapa["nome"])
    falado = sum(fim - inicio for _a, inicio, fim in audios.values())
    palavras = sum(len(f.split()) for f in ditas.values())
    original_s = roteiro_de_edicao.RoteiroDeEdicao.model_validate(original).duracao
    resumo = (f"Versão em inglês pronta: {len(audios)} trecho(s) narrado(s) em inglês, {roteiro.duracao:.0f} s (o original tem "
              f"{original_s:.0f} s), a fala a {round(palavras / falado * 60) if falado else 0} palavras por minuto (a régua "
              "americana: ~197). O lado a lado está na Conversa e na aba da versão.")
    contexto.anexar(pasta, resumo)
    registrar(resumo)
    if pontos:
        raise PrecisaOuvir(f"{resumo} O revisor americano deixou {len(pontos)} ponto(s) em aberto: "
                           + "; ".join(f"{p.get('trecho') or ''} {p.get('problema') or ''}".strip() for p in pontos)
                           + ". Confira antes de aprovar, ou peça correção.", sessao=sessao)
    registrar("Esperando a sua aprovação.")
    return sessao


# ------------------------------------------------------------------ o resto em inglês: os ajustes e o pacote

def regra_dos_ajustes(video: dict) -> str:
    """O que o pedido de ajuste (8M e 10) acrescenta na versão em inglês ("" nos outros vídeos)."""
    if not e_versao(video):
        return ""
    return ("\n\nEste vídeo é a versão em inglês, para o público dos EUA (tarefa 119): todo cartão e todo texto na tela fica "
            "em inglês americano. A fala vem da narração em inglês já gravada e não muda aqui: se o pedido mudar o que a "
            "voz diz, não mude os trechos; anote no CONTEXTO.md que a fala muda pela correção da 7M, que narra de novo.\n")


def extra_do_pacote(video: dict) -> str:
    """O que o pedido do pacote acrescenta na versão em inglês ("" nos outros vídeos)."""
    if not e_versao(video):
        return ""
    canal = video["canal_nome"]
    return (
        "\n\nESTE VÍDEO É A VERSÃO EM INGLÊS, para o público dos EUA (tarefa 119). Isto vale por cima do que o pedido diz de "
        "português e de Brasil:\n"
        "- Tudo o que vai ao público sai em inglês americano: o título, os títulos alternativos, a descrição, as tags, as "
        "palavras-chave, o comentário fixado, o texto das capas e o post das 18h. Pense como um produtor americano de Shorts "
        "do nicho: as buscas, as gírias e as referências de lá.\n"
        "- A pesquisa de palavras-chave abaixo é a do autocompletar do YouTube nos EUA.\n"
        f'- A frase do canal começa com "On {canal}, " e a linha de inscrição é "Subscribe for <a chamada do canal>: <link>". '
        'A linha das fontes é "Sources:".\n'
        '- Se este pacote criar a ficha de SEO do canal: tudo em inglês, "idioma": "Inglês (Estados Unidos)", "categoria" '
        'com o nome que o YouTube Studio mostra em português (Jogos, Educação, Entretenimento...) e "exigir_fontes": false '
        '(a linha "Sources:" entra mesmo assim quando o vídeo citar fontes).\n'
        "- O humanizer vale do mesmo jeito: ele é feito para o inglês.")


class SugestoesDoYouTubeNosEUA(seo.SugestoesDoYouTube):
    """O autocompletar do YouTube como um americano vê (o mesmo, em inglês e nos EUA)."""

    def sugerir(self, termo: str) -> list[str]:
        import urllib.parse
        import urllib.request
        url = seo.AUTOCOMPLETAR.replace("hl=pt-BR", "hl=en").replace("gl=BR", "gl=US")
        pedido = urllib.request.Request(url.format(urllib.parse.quote(termo.strip() + " ")), headers={"User-Agent": "TavaresEditor/1.0"})
        with urllib.request.urlopen(pedido, timeout=8) as resposta:
            dados = json.loads(resposta.read().decode("utf-8", errors="replace"))
        return [str(s) for s in (dados[1] if isinstance(dados, list) and len(dados) > 1 else [])][:seo.SUGESTOES_POR_TERMO]


def pesquisar_seo(etapas, video: dict, registrar) -> dict:
    """A pesquisa de palavras-chave da versão: o autocompletar nos EUA, pelo título e pela fala em inglês (sem a busca
    dos mais vistos, que é a do Brasil)."""
    pasta = Path(video["pasta"])
    sugestoes = etapas.ctx.sugestoes
    if isinstance(sugestoes, seo.SugestoesDoYouTube):  # o de verdade: o dos EUA; nos testes, o falso de sempre
        sugestoes = SugestoesDoYouTubeNosEUA()
    fala = " ".join(str(t.get("fala") or "") for t in (_ler_json(pasta / ARQUIVO) or {}).get("trechos") or [])
    registrar("Pesquisando as palavras-chave no YouTube dos EUA...")
    pesquisa = seo.pesquisar(pasta, video["titulo"], sugestoes, None, curto=video["formato"] == "vertical", assunto=fala,
                             nicho=f"{video.get('canal_nome') or ''}")
    for aviso in pesquisa["avisos"]:
        registrar(f"Aviso: {aviso}")
    return pesquisa
