"""Tarefa 117b (15/11, pedido do Wedson: "não limitar essas palavras, e sim o tempo [...] como a gente pode limitar o
tempo para não passar o tempo, porém as palavras não ficar tão regrada"): quanto o roteiro do Atlas novo leva na voz,
antes de narrar.

O limite de 235 palavras errava porque a palavra não tem tamanho fixo: "mil oitocentos e dezoito" são 4 palavras e 9
sílabas; "independentemente", 1 palavra e 7 sílabas. Nas narrações prontas, a voz do Lupa no Mapa fala de 175 a 200
palavras por minuto (a do Roma, até 218), mas de 0,171 a 0,186 s por sílaba: a sílaba é a régua firme. As pausas são as
do molde (as mesmas que o quadro-chave e o motor põem): a data que abre a frase, a pergunta, a resposta curta, o "Mas" e
o espaço depois do ponto.
"""
import re

from servidor import repeticao
from servidor.conferencia import BURACO_DA_HISTORIA, BURACO_DEPOIS_DO_PONTO, RESPIRO_DO_LACO
from servidor.projeto_mapa import (PAUSA_ANTES_DA_VIRADA, PAUSA_DEPOIS_DA_DATA, PAUSA_DEPOIS_DA_PERGUNTA,
                                   PAUSA_DEPOIS_DA_RESPOSTA, VIRADAS)

# medido nas narrações do Lupa no Mapa (0,171 a 0,186 s por sílaba) e do Roma em Mapas (0,156 a 0,181): o lado mais lento,
# para o vídeo não passar do tempo
SEGUNDOS_POR_SILABA = 0.18
_VOGAIS = re.compile(r"[aeiouyáéíóúâêôãõàü]+", re.IGNORECASE)
_PALAVRAS = re.compile(r"[^\W\d_]+|\d+", re.UNICODE)
_FIM_DE_FRASE = re.compile(r"(?<=[.!?…])\s+")
# a data ou o tempo que abre a frase ("Em mil oitocentos e dezoito,", "No século quinze,", "Dois anos depois,"): o
# quadro-chave põe numa cena só dela, com a pausa da data
_DATA_NO_COMECO = re.compile(r"^([^,]{0,60}\b(?:mil|século|séculos|ano|anos|década|décadas)\b[^,]{0,30},)\s+(.+)$",
                             re.IGNORECASE)


def silabas(texto: str) -> int:
    """As sílabas faladas, contadas pelos grupos de vogais de cada palavra (o ditongo conta uma)."""
    return sum(max(1, len(_VOGAIS.findall(p))) for p in _PALAVRAS.findall(texto))


def trechos(falas: list[str]) -> list[str]:
    """As falas como o quadro-chave as divide: uma frase por trecho, e a data que abre a frase num trecho só dela."""
    saida = []
    for fala in falas:
        for frase in _FIM_DE_FRASE.split(fala.strip()):
            if not frase:
                continue
            data = _DATA_NO_COMECO.match(frase)
            saida.extend([data.group(1), data.group(2)] if data else [frase])
    return saida


def _pausa_depois(trecho: str, seguinte: str) -> float:
    """A mesma ordem de projeto_mapa.pausas_da_historia; sem pausa do modo, o espaço do motor (buraco_da_historia)."""
    if trecho.endswith(","):
        return PAUSA_DEPOIS_DA_DATA
    if trecho.endswith("?"):
        return PAUSA_DEPOIS_DA_PERGUNTA
    if len(trecho.split()) <= 3 and trecho.endswith((".", "!")):
        return PAUSA_DEPOIS_DA_RESPOSTA
    if seguinte.lower().startswith(VIRADAS):
        return PAUSA_ANTES_DA_VIRADA
    return BURACO_DEPOIS_DO_PONTO if trecho.endswith((".", "!", "…")) else BURACO_DA_HISTORIA


def segundos_das_falas(falas: list[str]) -> float:
    """A fala (as sílabas na velocidade da voz) mais as pausas entre os trechos e a folga do laço no fim."""
    partes = trechos(falas)
    if not partes:
        return 0.0
    fala = sum(silabas(p) for p in partes) * SEGUNDOS_POR_SILABA
    pausas = sum(_pausa_depois(a, b) for a, b in zip(partes, partes[1:]))
    return fala + pausas + RESPIRO_DO_LACO


def segundos_do_roteiro(texto: str) -> float:
    """O tempo do roteiro.md na voz, só com as falas (a Embalagem e as seções que não são fala ficam de fora)."""
    return segundos_das_falas([fala for _lugar, fala in repeticao.falas_do_roteiro(texto)])
