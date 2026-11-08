"""Tarefa 11: chave do YouTube por perfil, números de cada vídeo por canal, decisão, skill do canal e placar.

O Google entra por um adaptador; aqui ele devolve respostas gravadas no formato da YouTube Data API v3.
"""
import json
from pathlib import Path

import pytest

from tests.servidor.apoio import CHAVE_BOA, ClaudeFalso, GoogleFalso, Painel, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa
from tests.servidor.test_migracao import origem, trazer  # noqa: F401 (fixture)
from tests.servidor.test_estudio import criar_perfil


@pytest.fixture
def google():
    return GoogleFalso()


@pytest.fixture
def c(tmp_path, google):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["skill"]), google=google)
    with cliente(app) as c:
        yield c


def perfil_com_chave(c, raiz):
    canal = criar_canal(c, raiz)
    perfil = c.get("/api/perfis").json()[0]
    assert c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA}).status_code == 200
    return perfil, canal


def pacote(video: dict, titulo: str) -> None:
    """O título publicado vem do pacote do vídeo (etapa 11)."""
    (Path(video["pasta"]) / "pacote.json").write_text(json.dumps({"titulo": titulo, "descricao": "", "tags": []}), encoding="utf-8")


# ---------------------------------------------------------------- chave do YouTube

def test_a_chave_fica_na_pasta_de_dados_e_so_volta_mascarada(c, tmp_path):
    perfil, _ = perfil_com_chave(c, tmp_path)

    situacao = c.get(f"/api/perfis/{perfil['id']}/youtube").json()

    assert situacao["tem_chave"] is True
    assert situacao["chave"].startswith("AIza") and situacao["chave"].endswith(CHAVE_BOA[-4:]) and CHAVE_BOA not in situacao["chave"]
    guardada = list((tmp_path / "dados").rglob("youtube.json"))
    assert len(guardada) == 1 and CHAVE_BOA in guardada[0].read_text(encoding="utf-8")
    assert CHAVE_BOA not in json.dumps(c.get("/api/perfis").json())


def test_chave_recusada_pelo_google_nao_e_guardada(c, tmp_path):
    criar_canal(c, tmp_path)
    perfil = c.get("/api/perfis").json()[0]

    r = c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": "AIza" + "Errad" * 7})

    assert r.status_code == 400 and "recusou" in r.json()["detail"]
    assert c.get(f"/api/perfis/{perfil['id']}/youtube").json()["tem_chave"] is False


def test_texto_que_nao_e_chave_e_recusado_sem_gastar_cota(c, tmp_path, google):
    criar_canal(c, tmp_path)
    perfil = c.get("/api/perfis").json()[0]

    r = c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": "minha senha"})

    assert r.status_code == 422 and google.chamadas == []


def test_cada_perfil_tem_a_sua_chave(c, tmp_path):
    perfil, _ = perfil_com_chave(c, tmp_path)
    esposa = criar_perfil_em(c, tmp_path, "Dini")

    assert c.get(f"/api/perfis/{esposa['id']}/youtube").json()["tem_chave"] is False
    assert c.get(f"/api/perfis/{perfil['id']}/youtube").json()["tem_chave"] is True


def criar_perfil_em(c, raiz, nome):
    return c.post("/api/perfis", json={"nome": nome, "pasta_estudio": str(raiz / f"estudio-{nome}")}).json()


def test_apagar_a_chave(c, tmp_path):
    perfil, _ = perfil_com_chave(c, tmp_path)

    c.delete(f"/api/perfis/{perfil['id']}/youtube")

    assert c.get(f"/api/perfis/{perfil['id']}/youtube").json()["tem_chave"] is False
    assert not list((tmp_path / "dados").rglob("youtube.json"))


# ---------------------------------------------------------------- números de cada vídeo

def test_colar_o_link_le_os_numeros_e_guarda_com_a_data(c, tmp_path):
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)

    r = c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtube.com/shorts/kR4mP1r4t01?feature=share"})
    lido = c.post(f"/api/videos/{video['id']}/metricas/ler")

    assert r.status_code == 200 and lido.status_code == 200, lido.text
    leitura = c.get(f"/api/videos/{video['id']}/metricas").json()["leituras"][-1]
    assert (leitura["visualizacoes"], leitura["curtidas"], leitura["comentarios"]) == (528, 41, 6)
    assert leitura["data"][:2] == "20"
    salvo = json.loads((Path(video["pasta"]) / "metricas.json").read_text(encoding="utf-8"))
    assert salvo[-1]["visualizacoes"] == 528


@pytest.mark.parametrize("link", ["https://www.youtube.com/watch?v=kR4mP1r4t01", "https://youtu.be/kR4mP1r4t01",
                                  "https://studio.youtube.com/video/kR4mP1r4t01/edit", "kR4mP1r4t01"])
def test_os_jeitos_de_link_do_youtube(c, tmp_path, link):
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)

    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": link})

    assert c.get(f"/api/videos/{video['id']}/metricas").json()["youtube_id"] == "kR4mP1r4t01"


def test_link_que_nao_e_do_youtube_e_recusado(c, tmp_path):
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)

    r = c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://vimeo.com/123"})

    assert r.status_code == 400 and "link" in r.json()["detail"]


def test_video_privado_ou_apagado_explica(c, tmp_path):
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/naoexiste01"})

    r = c.post(f"/api/videos/{video['id']}/metricas/ler")

    assert r.status_code == 404 and "privado" in r.json()["detail"]


def test_sem_chave_pede_a_chave(c, tmp_path):
    canal = criar_canal(c, tmp_path)
    video = criar_video(c, canal)
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/kR4mP1r4t01"})

    r = c.post(f"/api/videos/{video['id']}/metricas/ler")

    assert r.status_code == 409 and "chave do YouTube" in r.json()["detail"]


def test_cota_do_google_esgotada_explica(c, tmp_path, google):
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/kR4mP1r4t01"})
    google.cota_esgotada = True

    r = c.post(f"/api/videos/{video['id']}/metricas/ler")

    assert r.status_code == 429 and "cota" in r.json()["detail"]


def test_retencao_e_taxa_de_cliques_sao_digitadas(c, tmp_path):
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)

    c.put(f"/api/videos/{video['id']}/publicacao", json={"retencao": 62.5, "ctr": 4.8})
    ruim = c.put(f"/api/videos/{video['id']}/publicacao", json={"retencao": 140})

    metricas = c.get(f"/api/videos/{video['id']}/metricas").json()
    assert (metricas["retencao"], metricas["ctr"]) == (62.5, 4.8)
    assert ruim.status_code == 422


# ---------------------------------------------------------------- o canal inteiro de uma vez

def test_o_canal_no_youtube_e_conferido_ao_guardar(c, tmp_path):
    _, canal = perfil_com_chave(c, tmp_path)

    r = c.put(f"/api/canais/{canal['id']}/youtube", json={"link": "https://www.youtube.com/@RomaEmMapas"})
    errado = c.put(f"/api/canais/{canal['id']}/youtube", json={"link": "https://www.youtube.com/@OutroCanal"})

    assert r.status_code == 200 and r.json()["titulo"] == "Roma Em Mapas"
    assert errado.status_code == 404


def test_atualizar_o_canal_le_todos_os_videos_e_liga_pelo_titulo_publicado(c, tmp_path, google):
    _, canal = perfil_com_chave(c, tmp_path)
    piratas, lagos, sem_publicar = criar_video(c, canal, "Piratas"), criar_video(c, canal, "Lagos"), criar_video(c, canal, "Fucino")
    pacote(piratas, "Como Roma acabou com os piratas em 3 meses?")
    pacote(lagos, "Como Roma transformou dois lagos numa base naval?")
    c.put(f"/api/canais/{canal['id']}/youtube", json={"link": "@romaemmapas"})
    google.chamadas.clear()

    r = c.post(f"/api/canais/{canal['id']}/metricas/ler")

    assert r.status_code == 200, r.text
    placar = c.get(f"/api/canais/{canal['id']}/placar").json()
    por_titulo = {v["titulo"]: v for v in placar["videos"]}
    assert por_titulo["Piratas"]["visualizacoes"] == 528 and por_titulo["Lagos"]["visualizacoes"] == 1904
    assert por_titulo["Fucino"]["visualizacoes"] is None
    assert c.get(f"/api/videos/{lagos['id']}/metricas").json()["youtube_id"] == "kR4mL4g0s02"
    assert [n["titulo"] for n in placar["fora_do_painel"]] == ["Teste publicado fora do painel"]
    assert len(google.chamadas) <= 3  # lista de envios, números de até 50 vídeos de uma vez
    assert r.json()["unidades"] <= 3


def test_link_colado_vale_mais_que_o_titulo(c, tmp_path):
    _, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal, "Piratas")
    pacote(video, "Como Roma transformou dois lagos numa base naval?")  # título igual ao de outro vídeo
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/kR4mP1r4t01"})
    c.put(f"/api/canais/{canal['id']}/youtube", json={"link": "@romaemmapas"})

    c.post(f"/api/canais/{canal['id']}/metricas/ler")

    assert c.get(f"/api/videos/{video['id']}/metricas").json()["leituras"][-1]["visualizacoes"] == 528


def test_cota_do_dia_conta_por_perfil_e_para_no_limite(c, tmp_path):
    perfil, canal = perfil_com_chave(c, tmp_path)
    video = criar_video(c, canal)
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/kR4mP1r4t01"})
    antes = c.get(f"/api/perfis/{perfil['id']}/youtube").json()["cota"]

    c.post(f"/api/videos/{video['id']}/metricas/ler")
    depois = c.get(f"/api/perfis/{perfil['id']}/youtube").json()["cota"]
    arquivo = next((tmp_path / "dados").rglob("cota.json"))
    dados = json.loads(arquivo.read_text(encoding="utf-8"))
    arquivo.write_text(json.dumps({**dados, "usado": 10_000}), encoding="utf-8")
    sem_cota = c.post(f"/api/videos/{video['id']}/metricas/ler")
    arquivo.write_text(json.dumps({"dia": "2020-01-01", "usado": 10_000}), encoding="utf-8")  # outro dia no Pacífico: zerou
    outro_dia = c.post(f"/api/videos/{video['id']}/metricas/ler")

    assert depois["usado"] == antes["usado"] + 1 and depois["limite"] == 10_000 and depois["zera_em"]
    assert sem_cota.status_code == 429 and "zera" in sem_cota.json()["detail"]
    assert outro_dia.status_code == 200


# ---------------------------------------------------------------- decisão, skill do canal e placar

@pytest.fixture
def short01(tmp_path, google, origem):  # noqa: F811
    """O Short 01 trazido pela migração: etapas 6 a 11 concluídas e a 12 pronta."""
    claude = ClaudeFalso(cenarios=["skill"])
    app, sistema, desligou = montar(tmp_path, claude=claude, google=google)
    with cliente(app) as c:
        painel = Painel(c, sistema, app.state.voicestudio_falso, claude, desligou, tmp_path / "dados", tmp_path)
        perfil = criar_perfil(painel)
        trazer(painel, perfil, origem)
        canal = c.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"][0]["canais"][0]
        video = c.get(f"/api/canais/{canal['id']}/videos").json()[0]
        c.post("/api/fila/retomar")  # a fila abre pausada
        yield c, canal, video, claude


def test_o_short_01_trazido_ja_mostra_os_numeros_do_primeiro_dia(short01):
    c, canal, video, _ = short01

    metricas = c.get(f"/api/videos/{video['id']}/metricas").json()
    placar = c.get(f"/api/canais/{canal['id']}/placar").json()

    assert metricas["leituras"][0]["visualizacoes"] == 528 and metricas["leituras"][0]["inscritos_ganhos"] == 7
    assert placar["videos"][0]["visualizacoes"] == 528


def test_nao_validou_conclui_a_etapa_sem_mexer_na_skill(short01):
    c, canal, video, claude = short01

    r = c.post(f"/api/videos/{video['id']}/decisao", json={"validou": False, "porque": "Poucas views em 48 h."})

    assert r.status_code == 200
    final = etapa(c, video, 12)
    assert final["estado"] == "concluida" and "Não validou" in final["mensagem"]
    assert claude.chamadas == []
    assert not (Path(canal["pasta"]) / "skill").exists()
    assert c.get(f"/api/canais/{canal['id']}/placar").json()["videos"][0]["decisao"] == "nao_validou"


def test_validou_propoe_a_skill_e_ela_so_entra_com_aprovacao(short01):
    c, canal, video, claude = short01

    c.post(f"/api/videos/{video['id']}/decisao", json={"validou": True, "porque": "528 views no primeiro dia de um canal novo."})
    proposta = esperar(c, video, 12, "esperando_aprovacao")

    assert not (Path(canal["pasta"]) / "skill" / "SKILL.md").exists()  # ainda não: espera você
    assert "O que muda" in c.get(f"/api/videos/{video['id']}/metricas").json()["proposta"]
    pedido = claude.chamadas[0].texto
    assert "528" in pedido and "528 views no primeiro dia" in pedido

    c.post(f"/api/etapas/{proposta['id']}/aprovar")

    skill = (Path(canal["pasta"]) / "skill" / "SKILL.md").read_text(encoding="utf-8")
    assert "Versão 1" in skill and "Pergunta no título" in skill and "O que muda" not in skill
    assert etapa(c, video, 12)["estado"] == "concluida"


def test_a_skill_aprovada_vai_nos_pedidos_seguintes_e_a_anterior_fica_guardada(short01):
    c, canal, video, claude = short01
    for vez in range(2):
        c.post(f"/api/videos/{video['id']}/decisao", json={"validou": True, "porque": f"vez {vez}"})
        c.post(f"/api/etapas/{esperar(c, video, 12, 'esperando_aprovacao')['id']}/aprovar")

    pasta = Path(canal["pasta"]) / "skill"
    assert "Versão 2" in (pasta / "SKILL.md").read_text(encoding="utf-8")
    assert (pasta / "versoes" / "v01.md").is_file()
    assert "Pergunta no título" in claude.chamadas[1].texto  # o segundo pedido já leva a skill da versão 1


def test_descartar_a_proposta_deixa_a_skill_como_estava(short01):
    c, canal, video, _ = short01
    c.post(f"/api/videos/{video['id']}/decisao", json={"validou": True, "porque": "bom"})
    esperar(c, video, 12, "esperando_aprovacao")

    r = c.post(f"/api/videos/{video['id']}/proposta/descartar")

    assert r.status_code == 200 and etapa(c, video, 12)["estado"] == "concluida"
    assert not (Path(canal["pasta"]) / "skill" / "SKILL.md").exists()


def test_a_etapa_12_nao_roda_sem_a_sua_decisao(short01):
    c, _, video, claude = short01

    r = c.post(f"/api/etapas/{etapa(c, video, 12)['id']}/rodar")

    assert r.status_code == 400 and "Métricas" in r.json()["detail"]
    assert claude.chamadas == []


def test_placar_com_a_regra_da_fabrica_e_o_lembrete_de_monetizacao(short01, tmp_path):
    c, canal, video, _ = short01

    placar = c.get(f"/api/canais/{canal['id']}/placar").json()

    assert placar["testados"] == 1 and placar["meta"] == [10, 15]
    assert "10 a 15" in placar["regra"]
    assert "01/02/2027" in placar["monetizacao"] and "20 milhões" in placar["monetizacao"]


def test_canal_longo_nao_tem_o_lembrete_dos_shorts(c, tmp_path):
    perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Bíblia"}).json()
    canal = c.post(f"/api/nichos/{nicho['id']}/canais", json={"nome": "Escrituras", "canal_modelo": "@x", "formato": "longo",
                                                              "estilo": "documentario", "voz": {"id": "7de80535", "nome": "IA"}, "tipo_imagem": "pintura"}).json()

    assert c.get(f"/api/canais/{canal['id']}/placar").json()["monetizacao"] is None
