"""Tarefa 97: a rede de segurança dos Shorts para o 3.0. O teste monta os mesmos quadros com o motor de agora e com o
motor como estava antes do 3.0 (o commit REFERENCIA, tirado do Git), e eles têm de sair idênticos, pixel por pixel."""
import importlib.util
import subprocess
import tempfile
import uuid
from pathlib import Path

from tests.motores.conftest import MOTOR_MAPA, RAIZ, VOZ

# tarefa 96, o último commit antes do 3.0 (fa5f332), até a tarefa 122 (21/11): o Atlas 2.0 mudou de propósito (a câmera que
# afasta de verdade nas trocas de lugar, pedido do Wedson no vídeo 20 do Lupa no Mapa); os outros visuais saem iguais aos de
# fa5f332. É o que os Shorts desenham hoje.
REFERENCIA = "8b1e717"  # 21/11: o voo afasta na medida da distância (o vídeo 20 refeito)

FALA_1 = "Roma dominava o Mediterrâneo inteiro, e os navios levavam trigo do Egito até o porto de Óstia."
FALA_2 = "Do outro lado do mundo, no Brasil, ninguém sabia que Roma existia, e a mata cobria quase tudo."
FALA_3 = "Por isso o império precisava de estradas, de portos e de soldados em cada fronteira."


def projeto(tema: str) -> dict:
    """Um Short de teste com o que o visual desenha: a câmera, a viagem pelo globo, a legenda e os elementos dele."""
    s1 = [{"tipo": "titulo", "texto": "ROMA E O TRIGO", "em": "S01"},
          {"tipo": "rotulo", "texto": "Óstia", "pos": [12.3, 41.7], "em": ":Óstia"},
          {"tipo": "icone", "icone": "anchor", "pos": [12.5, 41.9], "tam": 90, "cor": "#1b4f9c", "em": ":navios"},
          {"tipo": "linha", "pontos": [[31.2, 30.0], [20.0, 34.0], [12.3, 41.7]], "cor": "#d7263d", "em": ":Egito", "fica": True},
          {"tipo": "seta", "de": [31.2, 30.0], "para": [25.0, 33.0], "em": ":trigo"}]
    s3 = [{"tipo": "faixa", "texto": "ESTRADAS E PORTOS", "em": "S03"},
          {"tipo": "icone", "icone": "crossed-swords", "pos": [10.0, 46.0], "tam": 100, "em": ":soldados"},
          {"tipo": "curtir", "em": ":estradas"}]
    if tema in ("atlas", "atlas2"):
        s1.append({"tipo": "pintar", "paises": ["Itália"], "cor": "#3fbf3f", "em": ":Roma"})
        s1.append({"tipo": "etiqueta", "texto": "trigo", "complemento": "do Egito", "pos": [31.2, 30.0], "em": ":Egito"})
        s3.append({"tipo": "rotulo", "texto": "Roma", "bandeira": "Itália", "pos": [12.5, 41.9], "em": ":império"})
    else:
        s3.append({"tipo": "cartao", "em": ":império", "y": 900,
                   "linhas": [{"icone": "castle", "numero": 400, "rotulo": "PORTOS", "em": ":portos"},
                              {"icone": "crossed-swords", "numero": 30000, "rotulo": "SOLDADOS", "em": ":soldados"}]})
    if tema == "atlas2":
        s1.append({"tipo": "contador", "valor": 400, "sufixo": " navios", "pos": {"x": 260, "y": 860}, "em": ":navios"})
        s3.append({"tipo": "selo", "pais": "Itália", "nome": True, "em": ":império"})
        s3.append({"tipo": "carimbo", "texto": "PAX ROMANA", "em": ":fronteira", "y": 520})
    cenas = [{"id": "S01", "texto": FALA_1, "camera": [16.0, 37.0, 1.6], "elementos": s1},
             {"id": "S02", "texto": FALA_2, "camera": [-50.0, -12.0, 1.2], "globo": {}, "elementos": []},
             {"id": "S03", "texto": FALA_3, "camera": [12.5, 43.0, 2.0], "elementos": s3}]
    if tema == "pergaminho":  # o mapa ilustrado cobre só o Mediterrâneo
        cenas[1] = {"id": "S02", "texto": FALA_2, "camera": [30.0, 35.0, 1.2], "elementos": []}
    return {"titulo": "Controle", "arquivo_saida": "c.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
            "legendas": True, "laco": True, "tema": tema, "cenas": cenas}


TEMAS = ("pergaminho", "satelite", "atlas", "atlas2")
INSTANTES = (0.0, 1.2, 3.4, 6.0, 7.5, 9.3, 12.0, 99.0)  # o começo, o título, os elementos, a viagem, a cena 3 e o fim


def _carregar(caminho: Path, nome: str):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    modulo = importlib.util.module_from_spec(spec); spec.loader.exec_module(modulo)
    return modulo


def motor_de_agora():
    return _carregar(MOTOR_MAPA, "motor_controle_agora")


def motor_de_referencia():
    """O motor do commit REFERENCIA, tirado do Git para um arquivo ao lado do motor de agora (os assets são os mesmos),
    carregado e apagado em seguida."""
    texto = subprocess.run(["git", "show", f"{REFERENCIA}:motores/mapa/mapa_shorts.py"], cwd=RAIZ, capture_output=True,
                           check=True).stdout
    destino = MOTOR_MAPA.parent / f"_controle_{uuid.uuid4().hex[:8]}.py"
    destino.write_bytes(texto)
    try:
        return _carregar(destino, "motor_controle_referencia")
    finally:
        destino.unlink(missing_ok=True)


def quadros(m, tema: str) -> list:
    """Os quadros do Short de teste nos INSTANTES, em 1080x1920, como o motor monta."""
    p = projeto(tema)
    pasta = Path(tempfile.mkdtemp(prefix=f"controle-{tema}-"))
    v = m.Video(p, m.Linha(p, str(pasta), teste=True))
    return [v.quadro(min(t, v.L.total - 0.02)).convert("RGB") for t in INSTANTES]
