"""Nomes de pasta que o Windows aceita."""
import re

PROIBIDOS = re.compile(r'[<>"/\\|?*\x00-\x1f]')
RESERVADOS = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
LIMITE = 80  # deixa folga para o caminho inteiro caber nos 260 caracteres do Windows


def nome_de_pasta(nome: str) -> str:
    """'Roma: o fim?' -> 'Roma - o fim'. Tira o que o Windows não aceita e evita nomes reservados."""
    limpo = PROIBIDOS.sub(" ", nome.replace(":", " -"))
    limpo = " ".join(limpo.split())[:LIMITE].strip(" .")
    if not limpo:
        return "sem nome"
    base, ponto, resto = limpo.partition(".")
    if base.upper() in RESERVADOS:
        limpo = f"{base}_{ponto}{resto}"
    return limpo
