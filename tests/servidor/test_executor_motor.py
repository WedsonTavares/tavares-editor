"""O executor de motores de verdade, com o motor do mapa desenhando os quadros de um projeto validado pelo painel."""
import json

import pytest
from PIL import Image

from servidor.motores import ExecutorDeMotor
from servidor.projeto_mapa import validar_e_completar
from tests.servidor.apoio import PROJETO_MAPA

pytestmark = pytest.mark.lento
VOZ = {"perfil": "7de80535", "nome": "IA", "modelo": "omnivoice", "idioma": "pt", "velocidade": 1.0, "num_step": 32}


def test_projeto_validado_pelo_painel_vira_tres_quadros_no_motor(tmp_path):
    (tmp_path / "projeto.json").write_text(json.dumps(PROJETO_MAPA, ensure_ascii=False), encoding="utf-8")
    validar_e_completar(tmp_path / "projeto.json", VOZ, "01_Piratas.mp4")
    eventos = []

    resultado = ExecutorDeMotor().rodar("mapa", tmp_path, ["--quadros", "10%,50%,90%"], eventos.append)

    assert resultado.ok, resultado.mensagem
    quadros = sorted((tmp_path / "quadro-chave").glob("*.png"))
    assert len(quadros) == 3 and all(Image.open(q).size == (1080, 1920) for q in quadros)
    assert any(e["fase"] == "quadros" for e in eventos)


def test_motor_sem_projeto_devolve_a_mensagem_de_erro(tmp_path):
    resultado = ExecutorDeMotor().rodar("mapa", tmp_path, ["--quadros", "50%"], lambda _: None)

    assert resultado.ok is False and "projeto.json" in resultado.mensagem


def test_motor_que_trava_e_parado_e_avisa(tmp_path):
    travado = tmp_path / "travado.py"
    travado.write_text("import time\nprint('começando', flush=True)\ntime.sleep(30)\n", encoding="utf-8")
    inicio = __import__("time").monotonic()

    resultado = ExecutorDeMotor(motores={"travado": travado}, inatividade_s=1).rodar("travado", tmp_path, [], lambda _: None)

    assert resultado.ok is False and "sem responder" in resultado.mensagem
    assert __import__("time").monotonic() - inicio < 10
