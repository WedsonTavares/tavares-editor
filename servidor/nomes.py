"""Nomes de pasta que o Windows aceita."""
import re

PROIBIDOS = re.compile(r'[<>"/\\|?*\x00-\x1f]')
# 11/11: o emoji do título ("a pé 🚶🌍") não vai para a pasta. No Windows ele derrubava o que escreve o caminho no padrão
# antigo (cp1252), como a saída do motor no fim do quadro-chave do vídeo 01 do Lupa no Mapa. O título continua com ele.
EMOJI = re.compile("[\U00010000-\U0010FFFF←-⇿⌀-⏿①-⓿■-➿⤀-⥿"
                   "⬀-⯿〰〽㊗㊙︀-️‍⃣]")
RESERVADOS = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
LIMITE = 80  # deixa folga para o caminho inteiro caber nos 260 caracteres do Windows


def nome_de_pasta(nome: str) -> str:
    """'Roma: o fim?' -> 'Roma - o fim'. Tira o que o Windows não aceita e o emoji, e evita nomes reservados."""
    limpo = PROIBIDOS.sub(" ", EMOJI.sub(" ", nome).replace(":", " -"))
    limpo = " ".join(limpo.split())[:LIMITE].strip(" .")
    if not limpo:
        return "sem nome"
    base, ponto, resto = limpo.partition(".")
    if base.upper() in RESERVADOS:
        limpo = f"{base}_{ponto}{resto}"
    return limpo
