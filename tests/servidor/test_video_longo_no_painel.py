"""Tarefa 100, o 3.0 no painel: o vídeo longo deitado, em takes. O formato é escolhido por vídeo, como o visual e a
duração (o canal e os Shorts continuam como estão): no canal de mapa, o vídeo "longo" sai deitado, no Atlas 2.0."""
from servidor.etapas import Etapas
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_documentario import CANAL_DOC
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video


def painel(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso())
    return app


def test_o_video_longo_e_escolhido_no_canal_de_mapa_e_sai_no_atlas_2(tmp_path):
    with cliente(painel(tmp_path)) as c:
        canal = criar_canal(c, tmp_path)
        r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Por que a Bolívia tem Marinha?", "formato": "longo"})
        short = criar_video(c, canal, "Lago Titicaca")
        lista = {v["id"]: v for v in c.get(f"/api/canais/{canal['id']}/videos").json()}

    assert r.status_code == 201, r.text
    longo = r.json()
    assert (longo["formato_proprio"], longo["tema_proprio"]) == ("longo", "atlas2")
    assert lista[longo["id"]]["formato_proprio"] == "longo"
    assert lista[short["id"]]["formato_proprio"] is None  # o Short continua como sempre


def test_as_etapas_veem_o_video_longo(tmp_path):
    from servidor.banco import Banco
    with cliente(painel(tmp_path)) as c:
        canal = criar_canal(c, tmp_path)
        longo = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Bolívia", "formato": "longo"}).json()
    with Banco(tmp_path / "dados").conexao() as con:
        video = Etapas.__new__(Etapas)._video(con, longo["id"])

    assert video["formato"] == "longo" and video["tema_mapa"] == "atlas2"


def test_o_longo_so_vale_no_mapa_e_no_atlas_2(tmp_path):
    with cliente(painel(tmp_path)) as c:
        canal = criar_canal(c, tmp_path)
        outro_visual = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "X", "formato": "longo", "visual": "atlas"})
        com_duracao = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Y", "formato": "longo", "duracao": 90})
        do_material = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Z", "formato": "longo", "jeito": "material"})
        perfil = c.get("/api/perfis").json()[0]
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Bíblia"}).json()
        doc = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL_DOC).json()
        no_doc = c.post(f"/api/canais/{doc['id']}/videos", json={"titulo": "W", "formato": "longo"})

    assert outro_visual.status_code == 400 and "Atlas 2.0" in outro_visual.json()["detail"]
    assert com_duracao.status_code == 400
    assert do_material.status_code == 400
    assert no_doc.status_code == 400 and "mapa" in no_doc.json()["detail"]
