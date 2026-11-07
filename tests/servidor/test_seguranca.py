"""Só o próprio PC, com o token da sessão, fala com o painel."""
from fastapi.testclient import TestClient

from tests.servidor.apoio import ENDERECO, TOKEN, montar


def test_sem_token_ou_com_token_errado_recebe_403(painel):
    c = painel.cliente
    assert c.get("/api/perfis", headers={"X-Tavares-Token": ""}).status_code == 403
    assert c.get("/api/perfis", headers={"X-Tavares-Token": "chute"}).status_code == 403


def test_token_tambem_vale_na_url_para_tocar_audio_e_video(tmp_path):
    # <audio src> e <video src> não mandam cabeçalho; o token vai na URL
    app, _, _ = montar(tmp_path)
    with TestClient(app, base_url=ENDERECO) as c:
        assert c.get("/api/perfis", params={"t": TOKEN}).status_code == 200
        assert c.get("/api/perfis").status_code == 403


def test_host_que_nao_e_o_proprio_pc_e_recusado_mesmo_com_token(painel):
    # um site com DNS apontando para 127.0.0.1 chega com o Host dele
    assert painel.cliente.get("/api/perfis", headers={"Host": "site-malicioso.com:8765"}).status_code == 403
    assert painel.cliente.get("/api/perfis", headers={"Host": "localhost:8765"}).status_code == 200


def test_origin_de_outro_site_e_recusado(painel):
    assert painel.cliente.post("/api/perfis", json={"nome": "X", "pasta_estudio": str(painel.raiz / "x")},
                               headers={"Origin": "https://site-malicioso.com"}).status_code == 403
    assert not (painel.raiz / "x").exists()
    assert painel.cliente.get("/api/perfis", headers={"Origin": ENDERECO}).status_code == 200


def test_a_tela_abre_sem_token_mas_so_pelo_endereco_local(tmp_path):
    tela = tmp_path / "tela"
    tela.mkdir()
    (tela / "index.html").write_text("<!doctype html><title>Tavares Editor</title>", encoding="utf-8")
    app, _, _ = montar(tmp_path, pasta_tela=tela)
    with TestClient(app, base_url=ENDERECO) as c:
        assert "Tavares Editor" in c.get("/").text
        assert c.get("/", headers={"Host": "site-malicioso.com"}).status_code == 403


def test_token_com_acento_e_recusado_sem_quebrar_o_servidor(painel):
    assert painel.cliente.get("/api/perfis", headers={"X-Tavares-Token": ""}, params={"t": "é"}).status_code == 403


def test_host_sem_a_porta_do_painel_e_recusado(painel):
    assert painel.cliente.get("/api/perfis", headers={"Host": "localhost"}).status_code == 403


def test_documentacao_automatica_da_api_fica_desligada(painel):
    for caminho in ("/docs", "/redoc", "/openapi.json"):
        assert painel.cliente.get(caminho).status_code == 404, caminho
