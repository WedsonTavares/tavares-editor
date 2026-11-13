"""Tarefa 89, o Atlas 2.0, passo 3: as animações novas (13/11), as do Short de referência que o modelo da Bolívia testou:
o contador que sobe, o selo da bandeira, o contorno que se desenha, o carimbo que bate, a miniatura do estado do Brasil
para comparar o tamanho e o anel que pulsa. O painel só as aceita no Atlas 2.0 (tests/servidor/test_atlas2_no_painel.py)."""
import importlib.util

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_atlas2_animacoes", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


CONTADOR = {"tipo": "contador", "valor": 400, "sufixo": " km", "legenda": "de costa", "pos": {"x": 260, "y": 900},
            "em": "S01+0.5", "dur": 1.0}
SELO = {"tipo": "selo", "pais": "Bolívia", "nome": True, "em": "S01+0.2"}
CONTORNO = {"tipo": "contorno", "pais": "Bolívia", "em": "S01+0.3", "dur": 1.0}
CARIMBO = {"tipo": "carimbo", "texto": "DIA DO MAR", "complemento": "23 DE MARÇO", "em": "S01+2.0", "y": 520}
MINIATURA = {"tipo": "miniatura", "pais": "Brasil", "estados": ["Pernambuco", "Alagoas"], "texto": "≈ Pernambuco + Alagoas",
             "pos": {"x": 820, "y": 1050}, "em": "S01+1.0"}
ANEL = {"tipo": "anel", "pos": [-69.3, -15.9], "em": "S01+0.5"}


def video(m, tmp_path, *elementos, nome="v"):
    p = {"titulo": "Animações", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2",
         "cenas": [{"id": "S01", "texto": "A Bolívia perdeu a costa no Pacífico e todo ano faz o Dia do Mar para lembrar.",
                    "camera": [-65.5, -18.5, 1.6], "elementos": [dict(e) for e in elementos]}]}
    pasta = tmp_path / nome
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def diferenca(a, b, caixa=None):
    a, b = np.asarray(a.convert("RGB"), dtype=float), np.asarray(b.convert("RGB"), dtype=float)
    if caixa:
        x0, y0, x1, y1 = caixa
        a, b = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
    return float(np.mean(np.abs(a - b)))


def caixa_de(v, t, tipo):
    caixas, _cx = v.medir(t)
    return next(b for dono, b in caixas if dono != "legenda" and dono.s["tipo"] == tipo)


def test_o_numero_em_portugues(m):
    assert m.numero_em_portugues(3800) == "3.800"
    assert m.numero_em_portugues(120000) == "120.000"
    assert m.numero_em_portugues(2.5, 1) == "2,5"


def test_o_contador_sobe_e_da_o_ding_quando_chega(m, tmp_path):
    v = video(m, tmp_path, CONTADOR)
    e = v.elems[0]
    valores = [e.valor_em(e.t0 + i * 0.1) for i in range(13)]

    assert valores[0] == 0 and valores[-1] == 400
    assert all(b >= a for a, b in zip(valores, valores[1:])) and 0 < valores[4] < 400
    x0, y0, x1, y1 = caixa_de(v, e.t0 + 1.5, "contador")
    assert x0 < 260 < x1 and y0 < 900 < y1  # onde o projeto pediu
    assert any(abs(t - (e.t0 + 1.0)) < 0.05 and "ding" in nome for t, nome, *_ in m.sons_do_mapa(v))


def test_o_selo_fica_no_pais_e_gira_com_o_globo(m, tmp_path):
    v = video(m, tmp_path, SELO)
    e = v.elems[0]
    x0, y0, x1, y1 = caixa_de(v, e.t0 + 0.6, "selo")
    cx = v.mapa.caixa(v.camera(e.t0 + 0.6))
    bx, by = v.mapa.para_tela(cx, *m.centro_do_lugar(m.aneis_de("Bolívia")))

    assert x0 < bx < x1 and y0 < by < y1
    assert 100 < x1 - x0 < 260  # a bandeira redonda e o nome embaixo


def test_o_contorno_se_desenha_aos_poucos(m, tmp_path):
    sem, com = video(m, tmp_path, nome="sem"), video(m, tmp_path, CONTORNO, nome="com")
    e = com.elems[0]

    comeco = diferenca(sem.quadro(e.t0 + 0.25), com.quadro(e.t0 + 0.25))
    pronto = diferenca(sem.quadro(e.t0 + 1.3), com.quadro(e.t0 + 1.3))
    assert 0 < comeco < pronto * 0.7


def test_o_carimbo_bate_grande_treme_e_faz_boom(m, tmp_path):
    v = video(m, tmp_path, CARIMBO)
    e = v.elems[0]

    assert e.escala_em(e.t0 + 0.02) > 1.5 and e.escala_em(e.t0 + 0.6) == pytest.approx(1.0)
    assert e.tremor_em(e.t0 + 0.25) != 0 and e.tremor_em(e.t0 + 0.8) == 0
    x0, y0, x1, y1 = caixa_de(v, e.t0 + 0.8, "carimbo")
    assert y0 < 520 < y1
    assert any(abs(t - e.t0) < 0.05 and "boom" in nome for t, nome, *_ in m.sons_do_mapa(v))


def test_a_miniatura_mostra_os_estados_e_o_texto(m, tmp_path):
    v = video(m, tmp_path, MINIATURA)
    e = v.elems[0]
    x0, y0, x1, y1 = caixa_de(v, e.t0 + 0.6, "miniatura")

    assert x0 < 820 < x1 and y0 < 1050 < y1
    im = e.imagem()
    a = np.asarray(im)
    amarelo = (a[..., 0] > 200) & (a[..., 1] > 170) & (a[..., 2] < 140) & (a[..., 3] > 200)
    assert amarelo.sum() > 3000  # os dois estados pintados


def test_o_anel_pulsa_em_volta_do_ponto(m, tmp_path):
    sem, com = video(m, tmp_path, nome="sem2"), video(m, tmp_path, ANEL, nome="com2")
    e = com.elems[0]
    cx = com.mapa.caixa(com.camera(e.t0 + 0.4))
    x, y = (int(round(c)) for c in com.mapa.para_tela(cx, -69.3, -15.9))
    perto = (x - 340, y - 340, x + 340, y + 340)

    assert diferenca(sem.quadro(e.t0 + 0.4), com.quadro(e.t0 + 0.4), perto) > 0.5
    assert diferenca(sem.quadro(e.t0 + 0.4), com.quadro(e.t0 + 0.4), (0, 1700, 1080, 1920)) == 0  # longe dele, nada
