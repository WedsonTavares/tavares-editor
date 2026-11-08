"""Tarefa 12: a pesquisa dos nichos aquecidos (canais gringos de até 3 semanas com 3 ou mais vídeos de 100 mil views).

Com a chave, a busca do Google (vídeos dos últimos 21 dias, por views) e a do yt-dlp ("Shorts deste mês") se somam, e a API
confere a data de criação, os inscritos e as views de cada canal. Sem chave, só o yt-dlp. Depois o Claude filtra pelas
regras da Fábrica. As respostas do Google e do yt-dlp estão gravadas em tests/servidor/youtube_gravado/mineracao.
"""
import json
import time
from pathlib import Path

import pytest

from tests.servidor.apoio import CHAVE_BOA, GRAVADO, ClaudeFalso, GoogleFalso, YtdlpFalso, cliente, montar

MAP_EXTRA, VELHO, UM_SUCESSO, COMPILACAO, ATLAS = ("UCmapExtraNovoValidado01", "UColdHistoryVelho000001", "UCnewTinyUmSucesso00001",
                                                     "UCclipsCompilacao000001", "UCatlasShortsSoYtdlp001")


@pytest.fixture
def pc(tmp_path):
    google, ytdlp, claude = GoogleFalso(pasta=GRAVADO / "mineracao"), YtdlpFalso(), ClaudeFalso(cenarios=["filtro"])
    app, *_ = montar(tmp_path, claude=claude, google=google, ytdlp=ytdlp)
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        yield c, perfil, google, ytdlp, claude


def com_chave(c, perfil):
    assert c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA}).status_code == 200


def pesquisar(c, perfil, **pedido) -> dict:
    r = c.post(f"/api/perfis/{perfil['id']}/pesquisas", json=pedido)
    assert r.status_code == 202, r.text
    fim = time.monotonic() + 15
    while time.monotonic() < fim:
        p = c.get(f"/api/pesquisas/{r.json()['id']}").json()
        if p["estado"] != "rodando":
            return p
        time.sleep(0.05)
    raise AssertionError("a pesquisa não terminou")


def test_pesquisa_geral_acha_os_canais_novos_que_ja_estouraram(pc):
    c, perfil, google, ytdlp, _ = pc
    com_chave(c, perfil)

    p = pesquisar(c, perfil)

    assert p["estado"] == "concluida", p
    ids = [x["canal_id"] for x in p["candidatos"]]
    assert ids[:2] == [MAP_EXTRA, ATLAS]  # mais sucessos e mais views primeiro; o Atlas veio só pela busca do yt-dlp
    assert VELHO not in ids and UM_SUCESSO not in ids
    assert [x["canal_id"] for x in p["promissores"]] == [UM_SUCESSO]  # um sucesso só: fica de olho
    mapa = p["candidatos"][0]
    assert (mapa["nome"], mapa["sucessos"], mapa["inscritos"], mapa["formato"]) == ("Map Extra", 3, 18300, "vertical")
    assert mapa["link"] == f"https://www.youtube.com/channel/{MAP_EXTRA}" and mapa["top"][0]["views"] == 2_700_000
    buscas = [params for caminho, params in google.chamadas if caminho == "search"]
    assert buscas and all(b["order"] == "viewCount" and b["publishedAfter"] for b in buscas)
    assert any("sp=EgQIBBAJ" in url for url in ytdlp.chamadas)  # "Shorts deste mês"


def test_o_claude_filtra_pelas_regras_da_fabrica_e_sugere_o_nome(pc):
    c, perfil, _, _, claude = pc
    com_chave(c, perfil)

    p = pesquisar(c, perfil)

    por_id = {x["canal_id"]: x for x in p["candidatos"]}
    assert por_id[COMPILACAO]["filtro"]["aprovado"] is False and "compilação" in por_id[COMPILACAO]["filtro"]["motivo"]
    assert por_id[MAP_EXTRA]["filtro"]["nome_brasileiro"] == "Roma em Mapas"
    pedido = claude.chamadas[0].texto
    assert "Best War Clips" in pedido and "fabrica-videos-dark" in pedido


def test_pesquisa_com_tema_busca_os_termos_do_tema(pc):
    c, perfil, google, _, _ = pc
    com_chave(c, perfil)

    pesquisar(c, perfil, tema="roman empire, ancient rome")

    assert {params["q"] for caminho, params in google.chamadas if caminho == "search"} == {"roman empire", "ancient rome"}


def test_a_estimativa_de_cota_vem_antes(pc):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)

    geral = c.get(f"/api/perfis/{perfil['id']}/pesquisas/estimativa").json()
    tema = c.get(f"/api/perfis/{perfil['id']}/pesquisas/estimativa", params={"tema": "roman empire"}).json()

    assert geral["unidades"] > tema["unidades"] >= 200
    assert geral["cota_livre"] <= 10_000 and geral["so_ytdlp"] is False


def test_sem_chave_segue_so_pelo_ytdlp_e_avisa(pc):
    c, perfil, google, _, _ = pc

    p = pesquisar(c, perfil)

    assert p["estado"] == "concluida"
    assert any("chave" in a for a in p["avisos"])
    assert MAP_EXTRA in [x["canal_id"] for x in p["candidatos"]]  # a aba do canal no yt-dlp dá as views
    assert google.chamadas == []


def test_a_pesquisa_fica_guardada_e_vence_em_7_dias(pc, tmp_path):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)
    p = pesquisar(c, perfil)
    pedido = Path(p["pasta"]) / "pedido.json"
    dados = json.loads(pedido.read_text(encoding="utf-8"))
    dados["criada_em"] = "2020-01-01T10:00:00"
    pedido.write_text(json.dumps(dados), encoding="utf-8")

    lista = c.get(f"/api/perfis/{perfil['id']}/pesquisas").json()

    assert [x["id"] for x in lista] == [p["id"]]
    assert lista[0]["desatualizada"] is True
    assert (Path(p["pasta"]) / "candidatos.json").is_file() and (Path(p["pasta"]) / "relatorio.md").is_file()


def test_escolher_um_candidato_cria_o_nicho_e_traz_o_canal_modelo(pc):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)
    p = pesquisar(c, perfil)

    r = c.post(f"/api/pesquisas/{p['id']}/escolher", json={"canal_id": MAP_EXTRA, "nome_do_nicho": "História em mapas"})

    assert r.status_code == 201, r.text
    escolha = r.json()
    assert escolha["nicho"]["nome"] == "História em mapas"
    assert escolha["canal"]["canal_modelo"] == f"https://www.youtube.com/channel/{MAP_EXTRA}"
    assert (escolha["canal"]["nome"], escolha["canal"]["formato"]) == ("Roma em Mapas", "vertical")
    contexto = (Path(escolha["nicho"]["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")
    assert "Map Extra" in contexto and "2.700.000" in contexto


def test_se_o_claude_falhar_os_numeros_continuam(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["falha"]), google=GoogleFalso(pasta=GRAVADO / "mineracao"), ytdlp=YtdlpFalso())
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        com_chave(c, perfil)

        p = pesquisar(c, perfil)

    assert p["estado"] == "concluida" and p["candidatos"]
    assert all(x["filtro"] is None for x in p["candidatos"])
    assert any("Claude" in a for a in p["avisos"])


def test_ytdlp_com_problema_nao_derruba_a_pesquisa_com_chave(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["filtro"]), google=GoogleFalso(pasta=GRAVADO / "mineracao"),
                     ytdlp=YtdlpFalso(falha=True))
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        com_chave(c, perfil)

        p = pesquisar(c, perfil)

    assert p["estado"] == "concluida" and MAP_EXTRA in [x["canal_id"] for x in p["candidatos"]]
    assert any("yt-dlp" in a for a in p["avisos"])


def test_uma_pesquisa_por_vez(pc):
    c, perfil, _, _, claude = pc
    com_chave(c, perfil)
    claude.cenarios[:] = ["lento"]

    primeira = c.post(f"/api/perfis/{perfil['id']}/pesquisas", json={})
    time.sleep(0.3)
    segunda = c.post(f"/api/perfis/{perfil['id']}/pesquisas", json={})
    claude.liberar.set()

    assert (primeira.status_code, segunda.status_code) == (202, 409)


def test_cota_do_google_que_acaba_no_meio_segue_pelo_ytdlp_e_guarda_o_que_achou(tmp_path):
    google = GoogleFalso(pasta=GRAVADO / "mineracao", cota_acaba_depois=4)  # a conferência da chave e 3 buscas
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["filtro"]), google=google, ytdlp=YtdlpFalso())
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        com_chave(c, perfil)

        p = pesquisar(c, perfil)

    assert p["estado"] == "concluida", p
    assert any("cota" in a for a in p["avisos"])
    assert MAP_EXTRA in [x["canal_id"] for x in p["candidatos"]]


def test_duas_pesquisas_no_mesmo_minuto_ficam_em_pastas_separadas(pc):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)

    a, b = pesquisar(c, perfil, tema="rome"), pesquisar(c, perfil, tema="rome, maps")

    assert a["pasta"] != b["pasta"]
    assert json.loads((Path(a["pasta"]) / "pedido.json").read_text(encoding="utf-8"))["tema"] == "rome"


def test_a_janela_e_os_idiomas_escolhidos_valem_na_busca_e_no_relatorio(pc):
    c, perfil, google, _, _ = pc
    com_chave(c, perfil)

    p = pesquisar(c, perfil, tema="rome", janela_dias=30, idiomas=["en", "de"])

    buscas = [params for caminho, params in google.chamadas if caminho == "search"]
    assert {b["relevanceLanguage"] for b in buscas} == {"en", "de"}
    assert "30 dias" in (Path(p["pasta"]) / "relatorio.md").read_text(encoding="utf-8")
    assert p["janela_dias"] == 30


def test_pesquisa_dentro_de_um_nicho_fica_na_pasta_dele(pc):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "História em mapas"}).json()

    r = c.post(f"/api/nichos/{nicho['id']}/pesquisas", json={"tema": "roman empire"})
    p = pesquisar_pronta(c, r.json()["id"])
    escolha = c.post(f"/api/pesquisas/{p['id']}/escolher", json={"canal_id": MAP_EXTRA}).json()

    assert Path(p["pasta"]).is_relative_to(Path(nicho["pasta"]))
    assert p["nicho_id"] == nicho["id"]
    assert escolha["nicho"]["id"] == nicho["id"]  # sem dizer o nicho, é o da pesquisa


def pesquisar_pronta(c, pesquisa_id):
    fim = time.monotonic() + 15
    while time.monotonic() < fim:
        p = c.get(f"/api/pesquisas/{pesquisa_id}").json()
        if p["estado"] != "rodando":
            return p
        time.sleep(0.05)
    raise AssertionError("a pesquisa não terminou")


def test_promissor_nao_vira_canal_modelo(pc):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)
    p = pesquisar(c, perfil)

    r = c.post(f"/api/pesquisas/{p['id']}/escolher", json={"canal_id": UM_SUCESSO, "nome_do_nicho": "X"})

    assert r.status_code == 409 and "sucesso" in r.json()["detail"]


def test_pesquisa_vencida_pede_para_pesquisar_de_novo_antes_de_escolher(pc):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)
    p = pesquisar(c, perfil)
    pedido = Path(p["pasta"]) / "pedido.json"
    pedido.write_text(json.dumps({**json.loads(pedido.read_text(encoding="utf-8")), "criada_em": "2020-01-01T10:00:00"}), encoding="utf-8")

    r = c.post(f"/api/pesquisas/{p['id']}/escolher", json={"canal_id": MAP_EXTRA, "nome_do_nicho": "X"})

    assert r.status_code == 409 and "de novo" in r.json()["detail"]


def test_sem_o_claude_instalado_os_numeros_ficam(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["nao_instalado"]), google=GoogleFalso(pasta=GRAVADO / "mineracao"),
                     ytdlp=YtdlpFalso())
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        com_chave(c, perfil)

        p = pesquisar(c, perfil)

    assert p["estado"] == "concluida" and p["candidatos"]
    assert any("Claude" in a for a in p["avisos"])


def test_sem_chave_a_regra_das_3_semanas_fica_como_aviso_para_o_claude(pc):
    c, perfil, _, _, claude = pc

    pesquisar(c, perfil)

    assert "não foi conferida" in claude.chamadas[0].texto
