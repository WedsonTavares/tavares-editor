"""Trechos de fala repetidos (tarefa 30, relato do Wedson em 08/11: duplicações na narração do Short 02).

A conferência da narração olha cada cena contra a fala dela. Se o Claude puser a mesma frase em duas cenas (o fim de uma
e o começo da outra), cada cena confere certinho, mas o vídeo diz a frase duas vezes. Aqui o painel compara as falas entre
si e com o roteiro aprovado: um trecho que aparece mais vezes nas falas do que no roteiro é duplicação.

A comparação é pelo som (`conferencia.fonetica`): "Cilícia" no roteiro e "Silícia" na fala são a mesma palavra.
Do roteiro, conta só a fala: a coluna Narração da tabela ou, sem ela, os parágrafos fora de Fontes, Notas e afins.
Os avisos mostram o trecho como está escrito, para achar com Ctrl+F, e não travam nada: você confere e decide.
"""
import re
import unicodedata
from collections import Counter

from servidor.conferencia import fonetica, palavras

MINIMO_ENTRE_PARTES = 6   # em qualquer lugar das falas: menos que isso pega expressão comum
MINIMO_NA_EMENDA = 3      # o fim de uma cena repetido no começo da seguinte (frase de Short tem 3 a 7 palavras)
MINIMO_NO_ROTEIRO = 8

# "4.000 km" e "a. C." são um pedaço só: separados, viram outras palavras na normalização
_PEDACO = re.compile(r"\d[\d.,]*\s*km\b|\b[ad]\.\s?c\.?|\S+", re.IGNORECASE)
_COLUNAS_DA_FALA = ("narra", "fala", "locu", "texto")  # nessa ordem: "Narração" ganha de "Texto"
_NAO_E_FALA = re.compile(r"fonte|refer|bibliograf|ajuste|nota|observa|link|embalagem|pron[uú]ncia",  # 51: título e palavra-chave
                         re.IGNORECASE)  # tarefa 121: a seção "Pronúncia" do roteiro numerado é só para a voz


def _sons(texto: str) -> tuple[list[str], list[tuple[int, int]]]:
    """Os sons do texto e, para cada um, onde está (início, fim) o pedaço do texto original de onde ele veio."""
    sons, origem = [], []
    for m in _PEDACO.finditer(texto):
        for p in palavras(m.group()):
            sons.append(fonetica(p))
            origem.append((m.start(), m.end()))
    return sons, origem


def _trechos(sons: list[str], tamanho: int) -> list[tuple[str, ...]]:
    return [tuple(sons[i:i + tamanho]) for i in range(len(sons) - tamanho + 1)]


def _mostrar(texto: str, tamanho: int = 60) -> str:
    texto = " ".join(texto.split()).rstrip(",;:")
    return texto if len(texto) <= tamanho else texto[:tamanho].rsplit(" ", 1)[0] + "…"


def _original(texto: str, origem: list[tuple[int, int]], i: int, j: int) -> str:
    """As palavras i até j-1, como estão escritas."""
    return _mostrar(texto[origem[i][0]:origem[j - 1][1]])


def _em(lugar: str) -> str:
    return ("no " + lugar[2:]) if lugar.startswith("o ") else ("na " + lugar[2:]) if lugar.startswith("a ") else "em " + lugar


def falas_do_roteiro(texto: str) -> list[tuple[str, str]]:
    """As partes faladas do roteiro, cada uma com o lugar dela. Numa tabela com a coluna da narração (Narração, Fala,
    Locução ou Texto), a fala é essa coluna, linha a linha ("a linha S04"), e o resto do arquivo não conta. Sem tabela
    assim, cada parágrafo é uma parte ("o parágrafo 3"), menos os títulos e as seções que não são fala (Fontes,
    Referências, Ajustes, Notas...)."""
    da_tabela, coluna, cabecalho = [], None, True
    for linha in texto.splitlines():
        if not linha.strip().startswith("|"):
            coluna, cabecalho = None, True
            continue
        celulas = [c.strip() for c in linha.strip().strip("|").split("|")]
        if cabecalho:
            nomes = [unicodedata.normalize("NFKD", c.lower()).encode("ascii", "ignore").decode() for c in celulas]
            coluna = next((i for chave in _COLUNAS_DA_FALA for i, n in enumerate(nomes) if chave in n), None)
            cabecalho = False
        elif coluna is not None and coluna < len(celulas) and not set("".join(celulas)) <= set("-: "):
            rotulo = celulas[0] if coluna and celulas[0] else str(len(da_tabela) + 1)
            da_tabela.append((f"a linha {rotulo}", celulas[coluna]))
    if da_tabela:
        return da_tabela

    partes, corpo, e_fala = [], [], True

    def fechar() -> None:
        if corpo and e_fala:
            partes.append((f"o parágrafo {len(partes) + 1}", " ".join(corpo)))
        corpo.clear()

    for linha in texto.splitlines():
        limpa = linha.strip()
        if not limpa or limpa.startswith("|"):
            fechar()
        elif limpa.startswith("#"):
            fechar()
            e_fala = not _NAO_E_FALA.search(limpa)
        else:
            corpo.append(limpa)
    fechar()
    return partes


def trechos_repetidos(partes: list[tuple[str, str]], roteiro: str) -> list[str]:
    """As duplicações entre as partes (cenas ou seções), em ordem, com onde aparecem. `partes`: (id, fala).
    Vale um trecho de 6 palavras ou mais dito mais vezes nas falas do que na fala do roteiro, e a emenda: o fim de uma
    parte repetido no começo da seguinte, a partir de 3 palavras."""
    roteiro_sons = [s for _lugar, fala in falas_do_roteiro(roteiro) for s in _sons(fala)[0]]
    sons = [(ident, fala, *_sons(fala)) for ident, fala in partes]
    achados, avisados = [], set()

    # a emenda: o fim de uma parte igual ao começo da seguinte
    for (id_a, fala_a, a, origem_a), (id_b, _fb, b, _ob) in zip(sons, sons[1:]):
        for k in range(min(len(a), len(b)), MINIMO_NA_EMENDA - 1, -1):
            trecho = tuple(a[-k:])
            if trecho == tuple(b[:k]) and Counter(_trechos(roteiro_sons, k))[trecho] < 2:
                achados.append(f"o fim de {id_a} se repete no começo de {id_b}: \"{_original(fala_a, origem_a, len(a) - k, len(a))}\"")
                avisados.add((id_a, id_b))
                break

    # em qualquer lugar: trecho longo dito mais vezes do que o roteiro diz
    no_roteiro = Counter(_trechos(roteiro_sons, MINIMO_ENTRE_PARTES))
    onde: dict[tuple[str, ...], list[tuple[int, int]]] = {}  # trecho: [(qual parte, posição)]
    for n, (_ident, _fala, s, _o) in enumerate(sons):
        for pos, trecho in enumerate(_trechos(s, MINIMO_ENTRE_PARTES)):
            onde.setdefault(trecho, []).append((n, pos))

    def repetido(trecho: tuple[str, ...]) -> bool:
        return len(onde.get(trecho, ())) > max(1, no_roteiro.get(trecho, 0))

    for trecho, vezes in onde.items():
        if not repetido(trecho):
            continue
        lugares = tuple(dict.fromkeys(sons[n][0] for n, _pos in vezes))
        if lugares in avisados:
            continue
        avisados.add(lugares)
        n, pos = vezes[0]
        _ident, fala, s, origem = sons[n]
        fim = pos + MINIMO_ENTRE_PARTES  # estende enquanto o trecho seguinte também se repete
        while fim < len(s) and repetido(tuple(s[fim - MINIMO_ENTRE_PARTES + 1:fim + 1])):
            fim += 1
        lugar = " e ".join(lugares) if len(lugares) > 1 else f"{lugares[0]} (duas vezes)"
        achados.append(f"um trecho se repete em {lugar}: \"{_original(fala, origem, pos, fim)}\"")
    return achados


def repetido_no_roteiro(texto: str) -> list[str]:
    """O que a fala do roteiro diz duas vezes, com o lugar e o texto: primeiro a parte inteira repetida (a linha da
    tabela ou o parágrafo), depois um trecho de 8 palavras ou mais repetido no meio do texto."""
    partes = [(lugar, fala, *_sons(fala)) for lugar, fala in falas_do_roteiro(texto)]
    achados, ja = [], {}
    cobertos: set[tuple[str, ...]] = set()
    for lugar, fala, sons, _o in partes:
        if len(sons) < 5:
            continue
        if tuple(sons) in ja:
            achados.append(f"{lugar} repete {ja[tuple(sons)]}: \"{_mostrar(fala)}\"")
            cobertos.update(_trechos(sons, MINIMO_NO_ROTEIRO))
        else:
            ja[tuple(sons)] = lugar

    # o texto inteiro em sequência, sabendo de que parte e de que posição veio cada som
    de_onde = [(n, pos) for n, p in enumerate(partes) for pos in range(len(p[2]))]
    trechos = _trechos([partes[n][2][pos] for n, pos in de_onde], MINIMO_NO_ROTEIRO)
    contagem = Counter(trechos)
    i = 0
    while i < len(trechos):
        if contagem[trechos[i]] > 1 and trechos[i] not in cobertos:
            fim = i
            while fim + 1 < len(trechos) and contagem[trechos[fim + 1]] > 1:
                fim += 1
            cobertos.update(trechos[i:fim + 1])  # a outra vez em que o trecho aparece não é avisada de novo
            outra = next(k for k in range(i + 1, len(trechos)) if trechos[k] == trechos[i])
            n, pos = de_onde[i]
            lugar, fala, sons, origem = partes[n]
            ultimo = de_onde[fim + MINIMO_NO_ROTEIRO - 1]
            ate = ultimo[1] + 1 if ultimo[0] == n else len(sons)
            lugar_outro = partes[de_onde[outra][0]][0]
            onde = f"duas vezes {_em(lugar)}" if lugar_outro == lugar else f"{_em(lugar)} e de novo {_em(lugar_outro)}"
            achados.append(f"um trecho de {fim - i + MINIMO_NO_ROTEIRO} palavras aparece {onde}: \"{_original(fala, origem, pos, ate)}\"")
            i = fim + 1
        else:
            i += 1
    return achados


def resumo(achados: list[str], ate: int = 3) -> str:
    """Os primeiros avisos e, se houver mais, quantos ficaram de fora."""
    texto = "; ".join(achados[:ate])
    return texto + (f"; e mais {len(achados) - ate}" if len(achados) > ate else "")
