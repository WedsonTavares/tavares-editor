"""A saída dos motores em UTF-8 e as pastas sem emoji (11/11). O quadro-chave do vídeo 01 do Lupa no Mapa ("Karl Bushby andou 28
anos para voltar para casa a pé 🚶🌍") desenhou os 38 quadros e caiu no fim: o motor escreve o caminho da pasta para o painel,
e no Windows a saída do processo usava o padrão antigo (cp1252), que não tem emoji. Três camadas, para não voltar:
o painel manda o motor escrever em UTF-8, cada motor se garante sozinho (também rodando pelo terminal) e a pasta do vídeo
novo não leva emoji (o título no YouTube continua com ele)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from servidor.motores import ExecutorDeMotor
from servidor.nomes import nome_de_pasta

RAIZ = Path(__file__).resolve().parents[2]
CAMINHO = "C:/Videos/01 - Karl Bushby andou 28 anos para voltar para casa a pé 🚶🌍"
MOTOR_DE_MENTIRA = """import json, sys
print('Desenhando...', flush=True)
print('@@ ' + json.dumps({'fase': 'pronto', 'arquivo': %r}, ensure_ascii=False), flush=True)
""" % CAMINHO


def sem_utf8_no_ambiente() -> dict:
    """O ambiente de um processo que não pediu UTF-8: no Windows, a saída por cano usa o cp1252."""
    return {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}


@pytest.mark.parametrize("titulo, pasta", [
    ("Karl Bushby andou 28 anos para voltar para casa a pé 🚶🌍", "Karl Bushby andou 28 anos para voltar para casa a pé"),
    ("A maior fronteira da França é com o Brasil 🇫🇷🇧🇷", "A maior fronteira da França é com o Brasil"),
    ("Aviões evitam o Tibete, e o problema está no chão ✈️⛰️", "Aviões evitam o Tibete, e o problema está no chão"),
    ("Roma: o fim?", "Roma - o fim"),  # o de sempre continua igual
    ("🌍", "sem nome"),
])
def test_a_pasta_nova_nao_leva_emoji(titulo, pasta):
    assert nome_de_pasta(titulo) == pasta


def test_o_painel_recebe_o_caminho_com_emoji_do_motor(tmp_path, monkeypatch):
    for chave in ("PYTHONIOENCODING", "PYTHONUTF8"):
        monkeypatch.delenv(chave, raising=False)
    script = tmp_path / "motor.py"
    script.write_text(MOTOR_DE_MENTIRA, encoding="utf-8")
    eventos = []

    resultado = ExecutorDeMotor({"teste": script}).rodar("teste", tmp_path, [], eventos.append)

    assert resultado.ok, resultado.mensagem
    assert resultado.final["arquivo"] == CAMINHO
    assert {"fase": "log", "mensagem": "Desenhando..."} in eventos


@pytest.mark.parametrize("motor", ["mapa/mapa_shorts.py", "documentario/montar_video.py", "edicao/editar_material.py"])
def test_cada_motor_escreve_em_utf8_mesmo_pelo_terminal(tmp_path, motor):
    """Rodando o motor à mão, sem o painel pedir UTF-8, a pasta com emoji não derruba a escrita."""
    pasta = tmp_path / "01 - a pé 🚶🌍"
    pasta.mkdir()

    r = subprocess.run([sys.executable, str(RAIZ / "motores" / motor), str(pasta), "--progresso-json"], capture_output=True,
                       env=sem_utf8_no_ambiente(), timeout=120)

    saida = (r.stdout + r.stderr).decode("utf-8", errors="replace")
    assert "UnicodeEncodeError" not in saida, saida[-1500:]
    assert "🚶🌍" in saida or r.returncode != 0  # o caminho chegou inteiro, ou o motor parou pelo motivo dele (sem projeto)
