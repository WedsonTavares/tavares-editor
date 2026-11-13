"""Tarefa 61a: a figurinha e o retrato do GeoGlobeTales no visual Atlas, desenhados de verdade pelo motor. A figurinha de
teste é um recorte azul (o painel deixaria a pessoa recortada pelo BiRefNet) com a foto original marrom por baixo."""
import json

import pytest
from PIL import Image, ImageDraw

from tests.motores.conftest import VOZ
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

AZUL = (40, 120, 230)       # a pessoa recortada
MARROM = (120, 80, 40)      # o fundo da foto original
BRANCO = (255, 255, 255)    # o contorno de figurinha, o balão e a borda do retrato
TEXTO = "Este homem saiu do Chile e foi andando sem parar até a casa dele"


def preparar_figurinha(pasta):
    """O que o painel deixa em figurinhas/: o recorte (PNG), a foto original e o registro."""
    (pasta / "figurinhas").mkdir(parents=True)
    original = Image.new("RGB", (900, 1600), MARROM)
    ImageDraw.Draw(original).ellipse((300, 500, 600, 1300), fill=AZUL)
    original.save(pasta / "figurinhas" / "andarilho.jpg", quality=95)
    recorte = Image.new("RGBA", (900, 1600), (0, 0, 0, 0))
    ImageDraw.Draw(recorte).ellipse((300, 500, 600, 1300), fill=AZUL + (255,))
    recorte.save(pasta / "figurinhas" / "andarilho.png")
    (pasta / "figurinhas" / "registro.json").write_text(json.dumps(
        {"Andarilho.jpg": {"arquivo": "andarilho.png", "original": "andarilho.jpg"}}), encoding="utf-8")


def projeto(pasta, elementos):
    pasta.mkdir()
    preparar_figurinha(pasta)
    lista = [{"id": "S01", "texto": TEXTO, "camera": [-35.0, -30.0, 1.0], "elementos": elementos}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Atlas", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": "atlas",
                                                    "cenas": lista}, ensure_ascii=False), encoding="utf-8")
    return pasta, tempos(lista)


def test_a_figurinha_tem_o_contorno_branco_o_nome_e_o_balao(tmp_path, ambiente):
    figurinha = {"tipo": "figurinha", "imagem": "File:Andarilho.jpg", "pos": {"x": 540, "y": 1150}, "tam": 600,
                 "nome": "Karl Bushby", "fala": "Só volto para casa a pé", "movimento": 0}
    pasta, t = projeto(tmp_path / "figurinha", [figurinha])

    quadro, = quadros(pasta, ambiente, t["S01"][1] - 0.1)

    assert contar(quadro, AZUL, (440, 900, 640, 1400), 30) > 30000  # a pessoa recortada
    assert contar(quadro, BRANCO, (400, 830, 680, 1470), 20) > 2500  # o contorno branco em volta dela
    assert contar(quadro, BRANCO, (100, 600, 540, 760), 20) > 1500  # o nome, em cima à esquerda
    assert contar(quadro, BRANCO, (560, 600, 1060, 860), 15) > 15000  # o balão de fala, em cima à direita


def test_a_figurinha_em_tela_cheia_mostra_a_foto_e_a_pessoa_destacada(tmp_path, ambiente):
    pasta, t = projeto(tmp_path / "cheia", [{"tipo": "figurinha", "imagem": "Andarilho.jpg", "tela_cheia": True}])

    quadro, = quadros(pasta, ambiente, t["S01"][1] - 0.1)

    assert contar(quadro, MARROM, (20, 860, 220, 1060), 30) > 30000  # a foto original cobre a tela (as bordas escurecem)
    assert contar(quadro, AZUL, (440, 900, 640, 1100), 30) > 15000  # a pessoa no mesmo lugar
    assert contar(quadro, BRANCO, (300, 500, 780, 1500), 20) > 2000  # com o contorno branco


def test_o_retrato_entra_grande_e_encolhe_ate_o_lugar(tmp_path, ambiente):
    retrato = {"tipo": "retrato", "imagem": "Andarilho.jpg", "pos": {"x": 300, "y": 1500}, "tam": 140, "entrada": 1.0}
    pasta, t = projeto(tmp_path / "retrato", [retrato])

    grande, pequeno = quadros(pasta, ambiente, t["S01"][0] + 0.08, t["S01"][0] + 1.5)

    meio, lugar = (390, 650, 690, 950), (230, 1430, 370, 1570)
    assert contar(grande, MARROM, meio, 30) + contar(grande, AZUL, meio, 30) > 40000  # grande no meio da tela
    assert contar(pequeno, MARROM, lugar, 30) + contar(pequeno, AZUL, lugar, 30) > 6000  # no lugar, pequeno
    assert contar(pequeno, BRANCO, lugar, 20) > 800  # com a borda branca do hexágono
    assert contar(pequeno, MARROM, meio, 30) + contar(pequeno, AZUL, meio, 30) < 500


def test_o_retrato_anda_pelo_caminho(tmp_path, ambiente):
    retrato = {"tipo": "retrato", "imagem": "Andarilho.jpg", "pos": [-70.0, -50.0], "grande": False, "forma": "circulo",
               "caminho": [[-70.0, -50.0], [-35.0, -30.0]], "andar": {"em": ":chile", "dur": 0.8}}
    pasta, t = projeto(tmp_path / "anda", [retrato])

    quadro, = quadros(pasta, ambiente, t["S01"][1] - 0.1)

    centro = (480, 900, 600, 1020)  # o fim do caminho é a câmera, no meio da tela
    assert contar(quadro, MARROM, centro, 30) + contar(quadro, AZUL, centro, 30) > 4000


VERMELHO_DO_X = (192, 40, 30)  # o X de "riscado", o mesmo do ícone


def test_a_figurinha_tambem_pode_ser_riscada(tmp_path, ambiente):
    """13/11, pedido do Wedson no vídeo 04 do Lupa ("sem ouro à vista e sem impérios ricos"): para dizer que falta algo, a
    figurinha 3D leva o X vermelho na palavra, como o ícone; antes, só o ícone chapado sabia ser riscado."""
    figurinha = {"tipo": "figurinha", "imagem": "Andarilho.jpg", "pos": {"x": 540, "y": 1000}, "tam": 500,
                 "movimento": 0, "riscar": ":parar"}
    pasta, t = projeto(tmp_path / "riscada", [figurinha])
    antes, depois = quadros(pasta, ambiente, t["S01"][0] + 0.8, t["S01"][1] - 0.1)

    caixa = (290, 750, 790, 1250)
    assert contar(antes, VERMELHO_DO_X, caixa, 40) < 500
    assert contar(depois, VERMELHO_DO_X, caixa, 40) > 3000
