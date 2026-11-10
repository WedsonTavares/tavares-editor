"""Tarefas 12 e 42: a pesquisa dos nichos quentes e aquecidos (canais gringos criados nos últimos 12 a 15 dias).

Com a chave, a busca do Google (vídeos da janela, por views) e a do yt-dlp (Shorts desta semana, por views, em muitos temas)
se somam, e a API confere a data de criação, os inscritos e as views de cada canal. Quente: 10 mil views por dia desde a
criação ou um vídeo com 100 mil; aquecido: 2 mil por dia ou um vídeo com 20 mil. Sem chave, só o yt-dlp. Depois o Claude
filtra pelas regras da Fábrica e junta os canais em nichos, com os temas. As respostas gravadas estão em
tests/servidor/youtube_gravado/mineracao.
"""
import json
import time
from pathlib import Path

import pytest

from servidor import mineracao
from tests.servidor.apoio import CHAVE_BOA, GRAVADO, ClaudeFalso, GoogleFalso, YtdlpFalso, cliente, montar

MAP_EXTRA, VELHO, UM_SUCESSO, COMPILACAO, ATLAS = ("UCmapExtraNovoValidado01", "UColdHistoryVelho000001", "UCnewTinyUmSucesso00001",
                                                     "UCclipsCompilacao000001", "UCatlasShortsSoYtdlp001")
GTA = "UCgtaNovoSemCemMil000001"  # 6 dias, 20 mil views por dia, nenhum vídeo de 100 mil: o critério antigo descartava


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
    assert [x["canal_id"] for x in p["promissores"]] == [UM_SUCESSO]  # só aquecido: fica de olho
    mapa = p["candidatos"][0]
    assert (mapa["nome"], mapa["sucessos"], mapa["inscritos"], mapa["formato"]) == ("Map Extra", 3, 18300, "vertical")
    assert mapa["link"] == f"https://www.youtube.com/channel/{MAP_EXTRA}" and mapa["top"][0]["views"] == 2_700_000
    buscas = [params for caminho, params in google.chamadas if caminho == "search"]
    assert buscas and all(b["order"] == "viewCount" and b["publishedAfter"] for b in buscas)
    assert any(f"sp={mineracao.SEMANA_POR_VIEWS}" in url for url in ytdlp.chamadas)  # Shorts desta semana, mais vistos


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

    temas = {params["q"] for caminho, params in google.chamadas if caminho == "search" and "relevanceLanguage" in params}
    assert temas == {"roman empire", "ancient rome"}  # as outras buscas são as dos vizinhos dos canais quentes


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

    p = pesquisar(c, perfil, tema="rome", janela_dias=14, idiomas=["en", "de"])

    buscas = [params for caminho, params in google.chamadas if caminho == "search" and "relevanceLanguage" in params]
    assert {b["relevanceLanguage"] for b in buscas} == {"en", "de"}
    assert "14 dias" in (Path(p["pasta"]) / "relatorio.md").read_text(encoding="utf-8")
    assert p["janela_dias"] == 14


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

    assert r.status_code == 409 and "aquecido" in r.json()["detail"]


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


# ------------------------------------------------------------------ tarefa 42: visão ampla, velocidade e nichos com temas

def test_canal_novo_sem_video_de_100_mil_mas_com_muitas_views_por_dia_e_quente(pc):
    """09/11: a onda de GTA 6 que o Claude do Cowork achou à mão (35 canais novos, o melhor Short com 83 mil) não aparecia:
    a regra antiga pedia 3 vídeos com 100 mil."""
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)

    p = pesquisar(c, perfil)

    quentes = {x["canal_id"]: x for x in p["candidatos"]}
    assert GTA in quentes
    gta = quentes[GTA]
    assert (gta["calor"], gta["dias"], gta["views_por_dia"], gta["sucessos"]) == ("quente", 6, 20_000, 0)
    tiny = next(x for x in p["promissores"] if x["canal_id"] == UM_SUCESSO)
    assert (tiny["calor"], tiny["views_por_dia"]) == ("aquecido", 3_000)


def test_a_pesquisa_geral_olha_muitos_temas_sem_gastar_a_cota(pc):
    c, perfil, google, ytdlp, _ = pc
    com_chave(c, perfil)

    pesquisar(c, perfil)

    buscas_ytdlp = [url for url in ytdlp.chamadas if "/results?" in url]
    assert len(buscas_ytdlp) >= 50  # visão ampla: dezenas de temas, de graça
    assert any("gta" in url.lower() or "gaming" in url.lower() for url in buscas_ytdlp)
    assert any("history" in url.lower() for url in buscas_ytdlp)
    buscas_api = [params for caminho, params in google.chamadas if caminho == "search"]
    assert len(buscas_api) <= 2 * len(mineracao.PRINCIPAIS) + mineracao.VIZINHOS  # a paga: os temas principais e os vizinhos


def test_os_nichos_vem_com_os_temas_e_o_calor(pc):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)

    p = pesquisar(c, perfil)

    nichos = p["nichos"]
    assert nichos and all(n["temas"] and n["canais"] and n["calor"] in ("quente", "aquecido") for n in nichos)
    gta = next(n for n in nichos if GTA in n["canais"])
    assert gta["nome"] == "GTA 6 e jogos" and gta["novos"] == 1 and gta["views_por_dia"] == 20_000
    assert "GTA 5 vs GTA 6 lado a lado" in gta["temas"]
    assert [n["calor"] for n in nichos] == sorted((n["calor"] for n in nichos), key=lambda k: k != "quente")
    relatorio = (Path(p["pasta"]) / "relatorio.md").read_text(encoding="utf-8")
    assert "GTA 6 e jogos" in relatorio and "GTA 5 vs GTA 6 lado a lado" in relatorio


def test_janela_padrao_de_12_dias_e_no_maximo_15(pc):
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)

    padrao = pesquisar(c, perfil, tema="rome")
    larga = pesquisar(c, perfil, tema="rome", janela_dias=40)  # pesquisar de novo uma pesquisa antiga, de 21 dias

    assert (padrao["janela_dias"], larga["janela_dias"]) == (12, 15)


def test_pesquisa_antiga_continua_abrindo(pc):
    """As pesquisas guardadas antes da tarefa 42 não têm calor, velocidade nem nichos."""
    c, perfil, _, _, _ = pc
    com_chave(c, perfil)
    p = pesquisar(c, perfil)
    arquivo = Path(p["pasta"]) / "resultado.json"
    antigo = json.loads(arquivo.read_text(encoding="utf-8"))
    for lista in ("candidatos", "promissores"):
        for x in antigo[lista]:
            for campo in ("calor", "dias", "views_por_dia", "melhor"):
                x.pop(campo, None)
    antigo.pop("nichos", None)
    arquivo.write_text(json.dumps(antigo, ensure_ascii=False), encoding="utf-8")

    de_novo = c.get(f"/api/pesquisas/{p['id']}")

    assert de_novo.status_code == 200
    assert de_novo.json()["nichos"] == [] and de_novo.json()["candidatos"][0]["calor"] is None


def test_a_pesquisa_procura_os_vizinhos_dos_canais_quentes(pc):
    """A bola de neve: com as palavras do vídeo que estourou num canal quente, o painel busca de novo e acha os canais
    que nasceram na mesma onda (foi assim que o Claude do Cowork chegou a 35 canais novos de GTA). Poucas buscas a mais."""
    c, perfil, google, _, _ = pc
    com_chave(c, perfil)

    pesquisar(c, perfil)

    buscas = [params["q"] for caminho, params in google.chamadas if caminho == "search"]
    vizinhas = [q for q in buscas if q not in {t for t, _i in mineracao.PRINCIPAIS}]
    assert "GTA 6 vs GTA 5 the water is" in vizinhas  # o título do vídeo mais visto do canal quente de GTA, sem símbolos
    assert len(vizinhas) <= mineracao.VIZINHOS
    p = c.get(f"/api/perfis/{perfil['id']}/pesquisas").json()[0]
    assert p["descartados"]["criado há mais de 12 dias"] == 1  # o canal velho que reaparece nos vizinhos conta uma vez
