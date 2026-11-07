"""Perfis: quem está usando o painel, cada um com a sua pasta do estúdio."""
from fastapi.testclient import TestClient

from tests.servidor.apoio import ENDERECO, TOKEN, montar


def test_criar_perfil_cria_a_pasta_do_estudio_e_aparece_na_lista(painel):
    pasta = painel.raiz / "estudio" / "Wedson"

    r = painel.cliente.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(pasta)})

    assert r.status_code == 201, r.text
    assert pasta.is_dir()
    lista = painel.cliente.get("/api/perfis").json()
    assert [(p["nome"], p["pasta_estudio"]) for p in lista] == [("Wedson", str(pasta))]


def test_lista_os_perfis_em_ordem_de_nome(painel):
    for nome in ("Wedson", "Ana"):
        painel.cliente.post("/api/perfis", json={"nome": nome, "pasta_estudio": str(painel.raiz / nome)})

    assert [p["nome"] for p in painel.cliente.get("/api/perfis").json()] == ["Ana", "Wedson"]


def test_nome_repetido_e_recusado_mesmo_com_maiusculas_diferentes(painel):
    painel.cliente.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(painel.raiz / "a")})

    r = painel.cliente.post("/api/perfis", json={"nome": " wedson ", "pasta_estudio": str(painel.raiz / "b")})

    assert r.status_code == 409
    assert "Já existe um perfil" in r.json()["detail"]
    assert not (painel.raiz / "b").exists()


def test_nome_vazio_e_pasta_relativa_sao_recusados(painel):
    assert painel.cliente.post("/api/perfis", json={"nome": "  ", "pasta_estudio": str(painel.raiz)}).status_code == 422
    assert painel.cliente.post("/api/perfis", json={"nome": "Ana", "pasta_estudio": "estudio/ana"}).status_code == 422


def test_sugestao_de_pasta_fica_na_area_de_trabalho(painel):
    r = painel.cliente.get("/api/perfis/sugestao-de-pasta", params={"nome": "Wedson"})

    assert r.json()["pasta"] == str(painel.raiz / "Desktop" / "Tavares Editor" / "estudio" / "Wedson")


def test_escolher_pasta_abre_a_janela_do_sistema_e_devolve_a_escolha(painel):
    painel.sistema.pasta_para_escolher = painel.raiz / "Outro disco"

    r = painel.cliente.post("/api/sistema/escolher-pasta", json={"sugestao": str(painel.raiz / "sugestao")})

    assert r.json() == {"pasta": str(painel.raiz / "Outro disco")}
    assert painel.sistema.pedidos == [("escolher_pasta", painel.raiz / "sugestao")]


def test_cancelar_a_janela_de_pastas_nao_escolhe_nada(painel):
    painel.sistema.pasta_para_escolher = None

    assert painel.cliente.post("/api/sistema/escolher-pasta", json={}).json() == {"pasta": None}


def test_dados_ficam_na_pasta_de_dados_e_sobrevivem_a_reabrir_o_painel(tmp_path):
    estudio = tmp_path / "estudio"
    app, _, _ = montar(tmp_path)
    with TestClient(app, base_url=ENDERECO, headers={"X-Tavares-Token": TOKEN}) as c:
        c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(estudio)})

    assert list((tmp_path / "dados").glob("*.db"))
    assert list(estudio.iterdir()) == []  # nada do painel dentro do estúdio

    app2, _, _ = montar(tmp_path)
    with TestClient(app2, base_url=ENDERECO, headers={"X-Tavares-Token": TOKEN}) as c:
        assert [p["nome"] for p in c.get("/api/perfis").json()] == ["Wedson"]


def test_caminho_com_ponto_ponto_fica_gravado_ja_resolvido(painel):
    r = painel.cliente.post("/api/perfis", json={"nome": "Ana", "pasta_estudio": str(painel.raiz / "a" / ".." / "b")})

    assert r.json()["pasta_estudio"] == str((painel.raiz / "b").resolve())


def test_dois_perfis_nao_dividem_a_mesma_pasta(painel):
    painel.cliente.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(painel.raiz / "estudio")})

    mesma = painel.cliente.post("/api/perfis", json={"nome": "Dini", "pasta_estudio": str(painel.raiz / "estudio")})
    dentro = painel.cliente.post("/api/perfis", json={"nome": "Dini", "pasta_estudio": str(painel.raiz / "estudio" / "x")})

    assert mesma.status_code == dentro.status_code == 409
    assert "Wedson" in mesma.json()["detail"]


def test_erro_de_validacao_vem_em_portugues(painel):
    r = painel.cliente.post("/api/perfis", json={"nome": "Ana"})

    assert r.status_code == 422
    assert r.json()["detail"] == "Falta preencher: pasta_estudio."
