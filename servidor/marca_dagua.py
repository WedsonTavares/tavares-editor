"""A marca d'água do canal (tarefa 41): o painel deixa o texto na pasta do vídeo antes de cada desenho, e o motor (mapa,
documentário ou meu material) grava na imagem, pequeno e meio transparente no alto à esquerda (motores/marca_dagua.py).

Pedido do Wedson em 09/11: "uma pequena marca d'água minha, para ninguém ficar copiando", com o @ de cada canal, "bem
discreto, para não atrapalhar os Shorts". O @ sai do link do canal guardado no Placar; sem ele, vai o nome do canal.
"""
import json
import re
from pathlib import Path
from urllib.parse import unquote

ARQUIVO = "marca-dagua.json"  # o mesmo nome que os motores leem
_ARROBA = re.compile(r"@[\w.\-]+")


def do_canal(link: str | None, nome: str) -> str:
    """"https://www.youtube.com/@RomaEmMapas" vira "@RomaEmMapas"; link sem @ (ou nenhum) fica com o nome do canal."""
    achado = _ARROBA.search(unquote(link or ""))
    return achado.group(0) if achado else " ".join(nome.split())


def gravar(pasta_video: Path, texto: str) -> None:
    """Deixa a marca para o motor. Só escreve quando muda (a data do arquivo não mexe à toa)."""
    arquivo = pasta_video / ARQUIVO
    conteudo = json.dumps({"texto": texto}, ensure_ascii=False)
    try:
        if arquivo.read_text(encoding="utf-8") == conteudo:
            return
    except OSError:
        pass
    arquivo.write_text(conteudo, encoding="utf-8")
