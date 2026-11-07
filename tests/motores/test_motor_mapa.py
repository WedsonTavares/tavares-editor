"""Testes de fumaça do motor do mapa ilustrado, pela linha de comando (a interface pública dele)."""
import pytest
from PIL import Image

from tests.motores.conftest import MOTOR_MAPA, eventos, rodar, sondar

pytestmark = pytest.mark.lento


def test_modo_teste_gera_mp4_vertical_em_1080p_sem_voicestudio(short_minimo, ambiente):
    r = rodar(MOTOR_MAPA, [short_minimo, "--teste", "--ate", "2"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    largura, altura, duracao = sondar(short_minimo / "_teste" / "teste.mp4", ambiente)
    assert (largura, altura) == (1080, 1920)
    assert 1.8 <= duracao <= 2.3


def test_modo_teste_nao_toca_nos_arquivos_de_verdade(short_minimo, ambiente):
    rodar(MOTOR_MAPA, [short_minimo, "--teste", "--ate", "1"], ambiente)

    assert sorted(p.name for p in short_minimo.iterdir()) == ["_teste", "projeto.json"]


def test_progresso_json_conta_os_quadros_e_avisa_quando_fica_pronto(short_minimo, ambiente):
    r = rodar(MOTOR_MAPA, [short_minimo, "--teste", "--ate", "1", "--progresso-json"], ambiente)

    assert r.returncode == 0, r.stderr[-1500:]
    ev = eventos(r.stdout)
    quadros = [e for e in ev if e["fase"] == "quadros"]
    assert quadros and quadros[-1]["feito"] == quadros[-1]["total"] == 30
    assert ev[-1]["fase"] == "pronto"
    assert ev[-1]["arquivo"].endswith("teste.mp4")


def test_quadros_gera_os_instantes_pedidos_sem_narracao_e_sem_voicestudio(short_minimo, ambiente):
    # sem --teste: o quadro-chave vem antes da narração, então não pode depender do VoiceStudio
    r = rodar(MOTOR_MAPA, [short_minimo, "--quadros", "0.5,50%,fim"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    pngs = sorted((short_minimo / "quadro-chave").glob("*.png"))
    assert len(pngs) == 3
    assert all(Image.open(p).size == (1080, 1920) for p in pngs)
    assert not (short_minimo / "teste.mp4").exists()
    assert not (short_minimo / "audio").exists()


def test_rodar_de_novo_continua_com_os_quadros_ja_desenhados(short_minimo, ambiente):
    args = [short_minimo, "--teste", "--ate", "1", "--manter-quadros", "--progresso-json"]
    assert rodar(MOTOR_MAPA, args, ambiente).returncode == 0

    r = rodar(MOTOR_MAPA, args, ambiente)

    primeiro = next(e for e in eventos(r.stdout) if e["fase"] == "quadros")
    assert primeiro["feito"] == primeiro["total"] == 30


def test_erro_sai_como_evento_e_codigo_diferente_de_zero(tmp_path, ambiente):
    r = rodar(MOTOR_MAPA, [tmp_path, "--teste", "--progresso-json"], ambiente)

    assert r.returncode != 0
    erro = eventos(r.stdout)[-1]
    assert erro["fase"] == "erro"
    assert "projeto.json" in erro["mensagem"]
