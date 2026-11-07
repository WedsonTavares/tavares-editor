"""Testes de fumaça do motor do documentário, pela linha de comando."""
import pytest
from PIL import Image

from tests.motores.conftest import MOTOR_DOC, eventos, rodar, sondar

pytestmark = pytest.mark.lento


def arquivos_do_motor():
    return sorted(p.name for p in MOTOR_DOC.parent.iterdir())


def test_modo_teste_monta_na_pasta_indicada_sem_internet_nem_voicestudio(documentario_minimo, ambiente):
    antes = arquivos_do_motor()

    r = rodar(MOTOR_DOC, [documentario_minimo, "--teste"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    largura, altura, duracao = sondar(documentario_minimo / "_teste" / "teste_longo.mp4", ambiente)
    assert (largura, altura) == (1920, 1080)
    assert 5 <= duracao <= 15  # 16 palavras a ~170 por minuto, mais as pausas
    assert arquivos_do_motor() == antes  # nada escrito ao lado do motor


def test_modo_teste_nao_toca_nos_arquivos_de_verdade(documentario_minimo, ambiente):
    rodar(MOTOR_DOC, [documentario_minimo, "--teste", "--rapido"], ambiente)

    assert sorted(p.name for p in documentario_minimo.iterdir()) == ["_teste", "narracao", "projeto.json"]


def test_progresso_json_avisa_cada_fase_e_o_arquivo_pronto(documentario_minimo, ambiente):
    r = rodar(MOTOR_DOC, [documentario_minimo, "--teste", "--rapido", "--progresso-json"], ambiente)

    assert r.returncode == 0, r.stderr[-2000:]
    ev = eventos(r.stdout)
    fases = [e["fase"] for e in ev]
    assert "imagens" in fases and "cenas" in fases
    cenas = [e for e in ev if e["fase"] == "cenas"]
    assert cenas[-1]["feito"] == cenas[-1]["total"]
    assert ev[-1]["fase"] == "pronto"
    assert ev[-1]["arquivo"].endswith("teste_longo_rapido.mp4")


def test_quadro_chave_gera_capa_e_grade_com_todas_as_imagens(documentario_minimo, ambiente):
    r = rodar(MOTOR_DOC, [documentario_minimo, "--quadro-chave", "--teste"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    capa = documentario_minimo / "_teste" / "quadro-chave" / "capa.jpg"
    grade = documentario_minimo / "_teste" / "quadro-chave" / "grade.jpg"
    assert Image.open(capa).size == (1280, 720)
    assert Image.open(grade).width >= 960
    assert not list(documentario_minimo.rglob("*.mp4"))


def test_rodar_de_novo_continua_com_as_cenas_ja_renderizadas(documentario_minimo, ambiente):
    args = [documentario_minimo, "--teste", "--rapido", "--progresso-json"]
    assert rodar(MOTOR_DOC, args, ambiente).returncode == 0

    r = rodar(MOTOR_DOC, args, ambiente)

    primeiro = next(e for e in eventos(r.stdout) if e["fase"] == "cenas")
    assert primeiro["feito"] == primeiro["total"] > 0


def test_sem_projeto_sai_com_evento_de_erro(tmp_path, ambiente):
    r = rodar(MOTOR_DOC, [tmp_path, "--teste", "--progresso-json"], ambiente)

    assert r.returncode != 0
    erro = eventos(r.stdout)[-1]
    assert erro["fase"] == "erro" and "projeto.json" in erro["mensagem"]
