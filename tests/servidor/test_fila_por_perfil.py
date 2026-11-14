"""Tarefa 114: a fila de cada perfil. Pedido do Wedson (14/11): "cliquei em retomar lá na Edilaine e começou a rodar o
Chile [do Wedson] [...] não pode interferir uma conta na outra". Cada perfil pausa e retoma o que é dele; continua um
trabalho por vez, porque a placa de vídeo é uma só. O Retomar sem perfil (o de antes) solta tudo, como sempre."""
from pathlib import Path

from servidor.banco import Banco
from tests.servidor.apoio import ClaudeFalso, cliente, montar, wav_mudo
from tests.servidor.test_dinamico_no_painel import criar_canal_dinamico
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa
from tests.servidor.test_material import video_de_material


def dois_perfis(c, tmp_path):
    """O Wedson com um roteiro na fila e a Edilaine com a 6M de um vídeo de material na fila (a fila abre pausada)."""
    do_wedson = criar_video(c, criar_canal(c, tmp_path / "w"), "Chile")
    c.post(f"/api/etapas/{etapa(c, do_wedson, 6)['id']}/rodar")
    canal_dela = criar_canal_dinamico(c, tmp_path / "e")
    dela = video_de_material(c, tmp_path / "e", canal_dela)
    wav_mudo(Path(dela["pasta"]) / "material" / "audios" / "fala.wav")
    c.post(f"/api/etapas/{etapa(c, dela, 6)['id']}/rodar")
    perfis = {p["nome"]: p["id"] for p in c.get("/api/perfis").json()}
    return do_wedson, dela, perfis


def test_o_retomar_da_edilaine_so_solta_o_que_e_dela(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        do_wedson, dela, perfis = dois_perfis(c, tmp_path)
        r = c.post("/api/fila/retomar", params={"perfil_id": perfis["Edilaine Tavares"]})
        esperar(c, dela, 6, "concluida", limite=20)
        visto_por_ela = c.get("/api/fila", params={"perfil_id": perfis["Edilaine Tavares"]}).json()
        visto_por_ele = c.get("/api/fila", params={"perfil_id": perfis["Wedson"]}).json()
        do_roteiro = etapa(c, do_wedson, 6)["estado"]

    assert r.status_code == 200
    assert do_roteiro == "na_fila"  # o roteiro do Wedson continua esperando o Retomar dele
    assert visto_por_ela["pausada"] is False and visto_por_ele["pausada"] is True


def test_cada_perfil_pausa_so_o_seu(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        do_wedson, dela, perfis = dois_perfis(c, tmp_path)
        c.post("/api/fila/retomar", params={"perfil_id": perfis["Wedson"]})
        c.post("/api/fila/pausar", params={"perfil_id": perfis["Edilaine Tavares"]})
        esperar(c, do_wedson, 6, "esperando_aprovacao", limite=20)
        dela_depois = etapa(c, dela, 6)["estado"]
        geral = c.get("/api/fila").json()

    assert dela_depois == "na_fila"
    assert geral["pausada"] is False  # sem perfil, a fila não está parada: o Wedson está rodando


def test_o_retomar_sem_perfil_solta_tudo_como_antes(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        do_wedson, dela, _ = dois_perfis(c, tmp_path)
        c.post("/api/fila/retomar")
        esperar(c, do_wedson, 6, "esperando_aprovacao", limite=20)
        esperar(c, dela, 6, "concluida", limite=20)


def test_reabrir_o_painel_volta_com_todos_os_perfis_pausados(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        _do_wedson, _dela, perfis = dois_perfis(c, tmp_path)
        c.post("/api/fila/retomar", params={"perfil_id": perfis["Edilaine Tavares"]})
    app2, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app2) as c:
        dela = c.get("/api/fila", params={"perfil_id": perfis["Edilaine Tavares"]}).json()

    assert dela["pausada"] is True
    with Banco(tmp_path / "dados").conexao() as con:  # o que ficou guardado do Retomar dela foi limpo na abertura
        assert not con.execute("SELECT 1 FROM ajuste WHERE chave LIKE 'fila_pausada:%' AND valor = '0'").fetchone()
