"""Nomes de pasta que o Windows aceita."""
import re

PROIBIDOS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def nome_de_pasta(nome: str) -> str:
    """Troca os caracteres que o Windows não aceita por hífen e tira espaços e pontos das pontas."""
    limpo = PROIBIDOS.sub("-", " ".join(nome.split())).strip(" .")
    return limpo or "sem nome"
