"""Tarefa 56: o esquema, o funcionamento desenhado e animado. Pedido do Wedson em 10/11, no Short 17 (o Coliseu): "senti
falta de ilustrações animadas nas explicações; a partir do segundo 5 ele deveria fazer ilustrações da explicação,
bonitinho, de como funcionava". A porta, o ingresso e o fluxo tinham ficado em título, cartão e texto sobre o mapa."""
import json

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ, rodar
from tests.motores.test_motor_desenhos import contar, quadros, tempos

pytestmark = pytest.mark.lento

PEDRA = (206, 192, 162)
VERMELHO = (168, 38, 31)
PAINEL = (80, 640, 1000, 1280)

ESQUEMA = {"tipo": "esquema", "titulo": "A PLANTA DO COLISEU", "em": ":planta", "ate": "S03:fim", "partes": [
    {"forma": "elipse", "centro": [0.5, 0.5], "raios": [0.46, 0.44], "material": "pedra", "em": ":planta"},
    {"forma": "elipse", "centro": [0.5, 0.5], "raios": [0.2, 0.17], "material": "areia", "rotulo": "ARENA", "em": ":arena"},
    {"forma": "anel", "centro": [0.5, 0.5], "raios": [0.46, 0.44], "n": 40, "em": ":portas"}],
    "fluxos": [{"radial": {"centro": [0.5, 0.5], "de": [0.22, 0.19], "para": [0.47, 0.45], "caminhos": 16},
                "n": 3, "dur": 1.0, "uma_vez": True, "em": "S03:saem", "tam": 22}]}


def cenas(esquema=ESQUEMA, s03=None):
    return [
        {"id": "S01", "texto": "Como o Coliseu esvaziava tão rápido?", "camera": [12.49, 41.89, 3.0],
         "elementos": [{"tipo": "titulo", "texto": "COLISEU", "em": ":como"}]},
        {"id": "S02", "texto": "Na planta, a arena fica no meio, e as portas fazem a volta inteira do prédio.",
         "elementos": [esquema] if esquema else [{"tipo": "titulo", "texto": "AS PORTAS", "em": ":planta"}]},
        {"id": "S03", "texto": "Quando o jogo acaba, todos saem pelos corredores ao mesmo tempo e o prédio fica vazio.",
         "elementos": s03 or []},
        {"id": "S04", "texto": "E você, sairia primeiro?", "elementos": [{"tipo": "faixa", "texto": "SAIRIA?", "em": ":sairia"}]},
    ]


def projeto(pasta, lista):
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Coliseu", "arquivo_saida": "c.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": True, "tema": "satelite", "cenas": lista},
                                                   ensure_ascii=False), encoding="utf-8")
    return pasta


def relatorio(pasta, ambiente):
    r = rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    return json.loads((pasta / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))["problemas"]


def test_as_partes_se_desenham_na_palavra(tmp_path, ambiente):
    lista = cenas()
    t = tempos(lista)
    pasta = projeto(tmp_path / "coliseu", lista)

    comeco, fim = quadros(pasta, ambiente, t["S02"][0] + 0.15, t["S02"][1] - 0.1)

    assert contar(fim, PEDRA, PAINEL, 18) > 60000  # a planta de pedra encheu o painel
    assert contar(comeco, PEDRA, PAINEL, 18) < contar(fim, PEDRA, PAINEL, 18) * 0.3  # e no começo ainda se desenhava


def test_o_fluxo_uma_vez_esvazia_o_predio(tmp_path, ambiente):
    lista = cenas()
    t = tempos(lista)
    pasta = projeto(tmp_path / "coliseu", lista)
    saem = t["S03"][0] + 5 * 60 / 165  # "saem" é a 6ª palavra da S03

    andando, vazio = quadros(pasta, ambiente, saem + 0.6, t["S03"][1] - 0.1)

    assert contar(andando, VERMELHO, PAINEL, 30) > 1500  # o público (os pontos vermelhos) andando pelos corredores
    assert contar(vazio, VERMELHO, PAINEL, 30) < 200  # cada um passou uma vez: o prédio esvaziou


def test_a_conferencia_acusa_a_explicacao_so_em_texto(tmp_path, ambiente):
    so_texto = relatorio(projeto(tmp_path / "texto", cenas(esquema=None)), ambiente)
    desenhado = relatorio(projeto(tmp_path / "desenho", cenas()), ambiente)

    acusadas = {p["cena"] for p in so_texto if p["tipo"] == "so_texto"}
    assert "S02" in acusadas and "S03" in acusadas  # o gancho (S01) e o fecho (S04) não entram
    assert "S01" not in acusadas and "S04" not in acusadas
    assert not [p for p in desenhado if p["tipo"] == "so_texto"], desenhado


def test_o_esquema_atravessa_os_passos_se_cada_um_acrescenta(tmp_path, ambiente):
    longo = {**ESQUEMA, "ate": "S04:fim", "fluxos": []}
    parado = relatorio(projeto(tmp_path / "parado", cenas(esquema=longo)), ambiente)
    com_fluxo = {**ESQUEMA, "ate": "S04:fim", "fluxos": ESQUEMA["fluxos"] + [{**ESQUEMA["fluxos"][0], "em": "S04:sairia"}]}
    andando = relatorio(projeto(tmp_path / "andando", cenas(esquema=com_fluxo)), ambiente)

    demais = [p for p in parado if p["tipo"] == "fica_demais"]
    assert demais and "S03" in demais[0]["texto"]  # na S03 nada novo entra no esquema
    assert not [p for p in andando if p["tipo"] == "fica_demais"], andando
