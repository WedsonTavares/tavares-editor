"""Tarefa 62, o ritmo do Atlas (11/11). Pedido do Wedson: os vídeos do GeoGlobeTales "são bem mais completos, com muitas
animações, várias variações, sincronia, fluidez". Lá, algo entra ou se mexe a cada 1 ou 2 segundos. No Atlas, a conferência
do desenho acusa o trecho de mais de 2,5 s sem nada novo, e ele volta para a IA; o satélite e o pergaminho não mudam."""
import json

import pytest

from tests.motores.conftest import VOZ
from tests.motores.test_motor_esquema import relatorio

pytestmark = pytest.mark.lento

PALAVRAS = ("um dois tres quatro cinco seis sete oito nove dez onze doze treze catorze quinze dezesseis dezessete dezoito "
            "dezenove vinte vinteum vintedois vintetres vintequatro").split()


def projeto(pasta, tema, palavras_com_rotulo):
    pasta.mkdir()
    elementos = [{"tipo": "rotulo", "texto": p.upper(), "pos": {"x": 540, "y": 300 + 150 * i}, "em": f":{p}", "fica": True}
                 for i, p in enumerate(palavras_com_rotulo)]
    lista = [{"id": "S01", "texto": " ".join(PALAVRAS) + ".", "camera": [-50.0, -15.0, 2.5],
              "elementos": [{"tipo": "titulo", "texto": "O RITMO", "em": ":um"}] + elementos}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Ritmo", "arquivo_saida": "r.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": True, "tema": tema,
                                                    "cenas": lista}, ensure_ascii=False), encoding="utf-8")
    return pasta


def parados(pasta, ambiente):
    return [p for p in relatorio(pasta, ambiente) if p["tipo"] == "parado"]


def test_no_atlas_o_trecho_sem_nada_novo_volta_para_a_ia(tmp_path, ambiente):
    achados = parados(projeto(tmp_path / "parado", "atlas", ["um"]), ambiente)

    assert achados and achados[0]["ate"] - achados[0]["de"] > 2.5
    assert "nada novo entra nem se mexe" in achados[0]["texto"]


def test_no_atlas_algo_novo_a_cada_um_ou_dois_segundos_passa(tmp_path, ambiente):
    a_cada_tres = PALAVRAS[::3]  # algo novo a cada 1,1 s, até perto do fim

    assert parados(projeto(tmp_path / "ritmo", "atlas", a_cada_tres), ambiente) == []


def test_no_satelite_a_regra_do_ritmo_nao_vale(tmp_path, ambiente):
    assert parados(projeto(tmp_path / "satelite", "satelite", ["um"]), ambiente) == []
