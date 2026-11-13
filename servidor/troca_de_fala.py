"""Trocar a frase de uma parte da narração, na aba Narração (pedido do Wedson em 09/11, no Short 03: a voz leu "ixam" no
lugar de "içam" e ele queria corrigir a palavra ali mesmo, sem refazer as etapas).

A troca vale para três lugares: a fala da cena (o que a voz lê), a legenda (o "texto", que guarda os números em
algarismos) e o trecho do roteiro aprovado. E avisa o desenho que entrava na palavra trocada: sem a palavra, o motor põe o
elemento no começo da cena, fora de sincronia.
"""
import difflib
import re
import unicodedata

CAMPOS_DE_TEMPO = ("em", "ate", "queda", "riscar", "emocao_em")
REFERENCIA = re.compile(r"^(S\d+[a-z]?)?:([^+\-]+)")
CONTEXTO_MAXIMO = 4  # palavras de cada lado para achar o trecho no roteiro uma vez só


def _norm(p: str) -> str:
    """Como o motor do mapa compara palavras: minúscula, sem acento, só letras e números."""
    p = unicodedata.normalize("NFD", p.lower())
    return re.sub(r"[^a-z0-9]+", "", "".join(c for c in p if unicodedata.category(c) != "Mn"))


def _tokens(texto: str) -> list[re.Match]:
    return list(re.finditer(r"\S+", texto))


def texto_novo(texto: str, fala_antiga: str, fala_nova: str) -> str:
    """A legenda depois da troca. Sem número (legenda igual à fala), é a fala nova. Com número, a troca é aplicada palavra
    por palavra na legenda, que guarda os algarismos; se a troca mexe no próprio número, a legenda vira a fala nova."""
    if texto.strip() == fala_antiga.strip():
        return fala_nova
    a = [m.group() for m in _tokens(fala_antiga)]
    b = [m.group() for m in _tokens(fala_nova)]
    t = [m.group() for m in _tokens(texto)]
    na, nt = [_norm(x) for x in a], [_norm(x) for x in t]
    onde: dict[int, int] = {}
    for bloco in difflib.SequenceMatcher(None, na, nt, autojunk=False).get_matching_blocks():
        for k in range(bloco.size):
            onde[bloco.a + k] = bloco.b + k
    for tag, i1, i2, j1, j2 in reversed(difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()):
        if tag == "equal":
            continue
        if i2 > i1:
            alvo = [onde.get(i) for i in range(i1, i2)]
            if None in alvo or alvo != list(range(alvo[0], alvo[0] + len(alvo))):
                return fala_nova
            t[alvo[0]:alvo[-1] + 1] = b[j1:j2]
        elif i1 > 0 and (i1 - 1) in onde:
            t[onde[i1 - 1] + 1:onde[i1 - 1] + 1] = b[j1:j2]
        elif i1 in onde:
            t[onde[i1]:onde[i1]] = b[j1:j2]
        else:
            return fala_nova
    return " ".join(t)


def trocar_no_roteiro(roteiro: str, fala_antiga: str, fala_nova: str) -> str | None:
    """O roteiro com o trecho trocado, ou None se o trecho não está lá (ou aparece mais de uma vez: não chuta). A frase
    inteira primeiro; senão, cada palavra trocada com as vizinhas, até o trecho aparecer uma vez só."""
    if roteiro.count(fala_antiga) == 1:
        return roteiro.replace(fala_antiga, fala_nova)
    if roteiro.count(fala_antiga) > 1:
        return None
    a, b = _tokens(fala_antiga), _tokens(fala_nova)
    trocas = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [m.group() for m in a], [m.group() for m in b],
                                                       autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        for k in range(1, CONTEXTO_MAXIMO + 1):
            lo, hi = max(0, i1 - k), min(len(a), i2 + k)
            if lo == hi:
                return None
            antigo = fala_antiga[a[lo].start():a[hi - 1].end()]
            novo = " ".join([m.group() for m in a[lo:i1]] + [m.group() for m in b[j1:j2]] + [m.group() for m in a[i2:hi]])
            achados = roteiro.count(antigo)
            if achados == 1:
                trocas.append((antigo, novo))
                break
            if achados == 0:
                return None
        else:
            return None
    for antigo, novo in trocas:
        if roteiro.count(antigo) != 1:  # duas trocas perto uma da outra: melhor não mexer
            return None
        roteiro = roteiro.replace(antigo, novo)
    return roteiro


def avisos_de_sincronia(projeto: dict, cena_id: str) -> list[str]:
    """O desenho (de qualquer cena) que entra numa palavra que a cena não fala mais."""
    cena = next(c for c in projeto["cenas"] if c["id"] == cena_id)
    palavras = [_norm(w) for w in cena.get("texto", "").split() if _norm(w)]
    avisos: list[str] = []

    def olhar(no, dona: str, tipo: str) -> None:
        if isinstance(no, list):
            for x in no:
                olhar(x, dona, tipo)
            return
        if not isinstance(no, dict):
            return
        tipo = no.get("tipo", tipo)
        for campo in CAMPOS_DE_TEMPO:
            valor = no.get(campo)
            if not isinstance(valor, str) or not (m := REFERENCIA.match(valor.strip())):
                continue
            alvo = _norm(m.group(2))
            if (m.group(1) or dona) == cena_id and alvo and alvo != "fim" and not any(p.startswith(alvo) for p in palavras):
                avisos.append(f'{dona}: o elemento {tipo} entra em "{valor}", palavra que a cena {cena_id} não fala mais; '
                              f"ele entraria no começo da cena, fora de sincronia. Corrija pelo Quadro-chave ou pelos Ajustes.")
        for chave, valor in no.items():
            if isinstance(valor, (list, dict)):
                olhar(valor, dona, tipo)

    for c in projeto["cenas"]:
        olhar(c.get("elementos", []), c["id"], "")
    return avisos
