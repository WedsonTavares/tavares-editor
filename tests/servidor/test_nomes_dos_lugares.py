"""Os nomes dos lugares no pintar, no destaque e na bandeira (11/11). No vídeo 01 do Lupa no Mapa, o painel recusou "Alaska" e
"Irã": as fronteiras vieram do Natural Earth em português de Portugal ("Irão", "Nova Iorque") e sem o nome dos estados em
inglês. O motor e o painel leem os mesmos apelidos (assets/satelite/apelidos.json), e o nome que não existe volta para a IA
com os parecidos, como a foto do Commons."""
import importlib.util
import json
from pathlib import Path

import pytest

from servidor.projeto_mapa import ProjetoInvalido, existe_a_bandeira, existe_o_destaque, validar_e_completar

RAIZ = Path(__file__).resolve().parents[2]
VOZ = {"perfil": "4733a968", "nome": "Voz Lupa no Mapa", "idioma": "pt"}


@pytest.fixture(scope="module")
def motor():
    spec = importlib.util.spec_from_file_location("motor_mapa_nomes", RAIZ / "motores" / "mapa" / "mapa_shorts.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.mark.parametrize("pais, estado", [
    ("Irã", None), ("EUA", None), ("Vietnã", None), ("Holanda", None), ("República Tcheca", None),
    ("Estados Unidos", "Alaska"), (None, "Alaska"), ("EUA", "Nova York"), (None, "Hawaii"), ("Canadá", "Quebec"),
    ("Irão", None), ("Estados Unidos", "Alasca"),  # os de antes continuam valendo
])
def test_o_painel_e_o_motor_aceitam_o_nome_do_brasil_e_o_ingles(motor, pais, estado):
    assert existe_o_destaque(pais, estado)
    assert motor.aneis_de(pais, estado)


def test_a_bandeira_aceita_o_nome_do_brasil():
    assert existe_a_bandeira("Irã") and existe_a_bandeira("EUA")


def test_o_estado_do_apelido_tem_de_ser_do_pais_dito(motor):
    assert not existe_o_destaque("Canadá", "Alaska")
    assert motor.aneis_de("Canadá", "Alaska") is None


def test_o_nome_que_nao_existe_volta_com_os_parecidos(tmp_path):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "X", "cenas": [{"id": "S01", "texto": "O Brasil.", "camera": [-52.0, -12.0, 1.0],
                                                            "elementos": [{"tipo": "pintar", "pais": "Brasill"}]}]}),
                       encoding="utf-8")
    with pytest.raises(ProjetoInvalido) as erro:
        validar_e_completar(arquivo, VOZ, "01_X.mp4", "atlas")

    assert "parecidos: Brasil" in str(erro.value)
