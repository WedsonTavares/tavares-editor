"""A amostra da voz e o texto dela no perfil do VoiceStudio (09/11, Short 03).

Com a amostra de até 20 s, o VoiceStudio passa o texto do perfil ao OmniVoice como "o que a amostra fala". A palavra do
texto que a amostra não fala, o modelo fala no começo da parte nova e come o começo da fala de verdade: 24 das 30 partes
do Short 03 saíram com "...por uma frota portuguesa" na frente. Esse texto o VoiceStudio faz ao salvar o perfil, pelo
transcritor, que inventa o fim da frase quando a amostra acaba no meio dela. Refazer a parte não resolve; corrigir o texto
do perfil, sim.
"""
import difflib

from servidor.conferencia import fonetica, palavras

LIMITE_DO_TEXTO_S = 20.0  # acima disso o VoiceStudio ignora o texto do perfil e escolhe sozinho 15 s da amostra
DURACAO_MINIMA_S = 0.03   # palavra mais curta que isso o transcritor não ouviu: inventou (fica no último instante)
SOBRA_MINIMA = 3          # uma ou duas palavras diferentes são erro do transcritor (nome próprio), não sobra


def sobra(texto_da_amostra: str, transcricao: dict) -> list[str]:
    """Os trechos do texto do perfil que a amostra não fala, como estão escritos no texto. `transcricao`: a amostra
    transcrita com o tempo de cada palavra ({"duracao", "palavras": [{"palavra", "inicio", "fim"}]})."""
    if not texto_da_amostra.strip() or (transcricao.get("duracao") or 0) > LIMITE_DO_TEXTO_S:
        return []
    tokens = texto_da_amostra.split()
    escritas, de_qual_token = [], []
    for i, token in enumerate(tokens):
        for p in palavras(token):
            escritas.append(fonetica(p))
            de_qual_token.append(i)
    faladas = [fonetica(p) for w in transcricao.get("palavras", []) if w["fim"] - w["inicio"] >= DURACAO_MINIMA_S
               for p in palavras(w["palavra"])]
    casadas = set()
    for bloco in difflib.SequenceMatcher(None, escritas, faladas, autojunk=False).get_matching_blocks():
        casadas.update(range(bloco.a, bloco.a + bloco.size))
    fora = [de_qual_token[i] for i in range(len(escritas)) if i not in casadas]
    if len(fora) < SOBRA_MINIMA:
        return []
    trechos, atual = [], [fora[0]]
    for i in fora[1:]:
        if i - atual[-1] <= 1:
            if i != atual[-1]:
                atual.append(i)
        else:
            trechos.append(atual)
            atual = [i]
    trechos.append(atual)
    return [" ".join(tokens[t] for t in trecho) for trecho in trechos]


def aviso(nome_da_voz: str, trechos: list[str]) -> str:
    citados = ", ".join(f'"{t}"' for t in trechos)
    return (f'A voz "{nome_da_voz}" ia pôr palavras a mais na narração: o texto da amostra dela no VoiceStudio traz '
            f"{citados}, que a amostra não fala, e a voz lê isso no começo de cada parte. No VoiceStudio, abra a voz "
            f'"{nome_da_voz}" e tire esse trecho do texto da amostra (ou grave a amostra de novo). Depois rode a narração '
            "de novo.")
