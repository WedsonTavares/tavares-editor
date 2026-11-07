"""O painel só vive com a janela aberta: sem sinal de vida, ele desliga."""
import time

from fastapi.testclient import TestClient

from tests.servidor.conftest import ENDERECO, TOKEN, montar


def abrir(tmp_path, **config):
    app, _, desligou = montar(tmp_path, **config)
    return TestClient(app, base_url=ENDERECO, headers={"X-Tavares-Token": TOKEN}), desligou


def test_sem_sinal_de_vida_o_painel_desliga(tmp_path):
    cliente, desligou = abrir(tmp_path, limite_sinal_s=0.3, carencia_inicial_s=0.3)
    with cliente as c:
        c.post("/api/sinal-de-vida")
        assert desligou.wait(3)


def test_recarregar_a_pagina_nao_desliga(tmp_path):
    cliente, desligou = abrir(tmp_path, limite_sinal_s=0.5, carencia_inicial_s=0.5)
    with cliente as c:
        fim = time.monotonic() + 1.5
        while time.monotonic() < fim:  # sinais a cada 0,2 s, como uma janela aberta (um F5 dura menos que o limite)
            c.post("/api/sinal-de-vida")
            time.sleep(0.2)
        assert not desligou.is_set()


def test_a_janela_tem_um_tempo_para_abrir_antes_do_primeiro_sinal(tmp_path):
    cliente, desligou = abrir(tmp_path, limite_sinal_s=0.2, carencia_inicial_s=1.0)
    with cliente:
        time.sleep(0.5)
        assert not desligou.is_set()
        assert desligou.wait(3)


def test_fechar_painel_desliga(painel):
    r = painel.cliente.post("/api/sistema/fechar")

    assert r.status_code == 200
    assert painel.desligou.wait(2)
