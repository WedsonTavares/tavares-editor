"""Apagar do painel o nicho, o canal ou o vídeo criado errado (pedido do Wedson em 08/11), sempre com a pasta recuperável."""
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_estudio import CANAL, criar_nicho, criar_perfil, escolher
from tests.servidor.test_fila_e_roteiro import criar_video, esperar, etapa


def canal_com_video(painel):
    perfil = criar_perfil(painel)
    nicho = criar_nicho(painel, perfil).json()
    canal = painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
    video = criar_video(painel.cliente, canal)
    return perfil, nicho, canal, video


def test_apagar_o_video_manda_a_pasta_para_a_lixeira(painel):
    _, _, canal, video = canal_com_video(painel)

    r = painel.cliente.delete(f"/api/videos/{video['id']}", params={"lixeira": True})

    assert r.status_code == 200, r.text
    assert painel.cliente.get(f"/api/canais/{canal['id']}/videos").json() == []
    assert not Path(video["pasta"]).exists() and ("lixeira", Path(video["pasta"])) in painel.sistema.pedidos
    assert r.json()["pasta"] == "lixeira"


def test_tirar_o_canal_so_do_painel_deixa_a_pasta(painel):
    perfil, _, canal, _ = canal_com_video(painel)

    r = painel.cliente.delete(f"/api/canais/{canal['id']}", params={"lixeira": False})

    assert r.status_code == 200
    assert painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"][0]["canais"] == []
    assert Path(canal["pasta"]).is_dir() and r.json()["pasta"] == "mantida"


def test_apagar_o_nicho_leva_os_canais_e_os_videos_junto(painel):
    perfil, nicho, canal, video = canal_com_video(painel)

    r = painel.cliente.delete(f"/api/nichos/{nicho['id']}", params={"lixeira": True})

    assert r.json()["removidos"] == {"nichos": 1, "canais": 1, "videos": 1}
    assert painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"] == []
    assert not Path(nicho["pasta"]).exists()
    assert painel.cliente.get(f"/api/videos/{video['id']}/etapas").json() == []


def test_a_pasta_que_ja_era_sua_nunca_vai_para_a_lixeira(painel):
    perfil = criar_perfil(painel)
    minha = painel.raiz / "Videos Dark Tavares" / "Nicho 2 - Roma em Mapas (Shorts)"
    minha.mkdir(parents=True)
    (minha / "meu-arquivo.txt").write_text("importante", encoding="utf-8")
    escolher(painel, minha)
    nicho = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(minha)}).json()
    canal = painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()

    r = painel.cliente.delete(f"/api/nichos/{nicho['id']}", params={"lixeira": True})

    assert r.status_code == 200 and r.json()["pasta"] == "sua"
    assert (minha / "meu-arquivo.txt").read_text(encoding="utf-8") == "importante"
    assert not Path(canal["pasta"]).exists()  # o canal o painel criou: esse vai para a Lixeira


def test_com_etapa_rodando_espera_e_o_que_estava_na_fila_sai(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "História"}).json()
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
        rodando, na_fila = criar_video(c, canal, "A"), criar_video(c, canal, "B")
        c.post(f"/api/etapas/{etapa(c, rodando, 6)['id']}/rodar")
        c.post(f"/api/etapas/{etapa(c, na_fila, 6)['id']}/rodar")
        c.post("/api/fila/retomar")
        esperar(c, rodando, 6, "rodando")

        recusado = c.delete(f"/api/videos/{rodando['id']}", params={"lixeira": True})
        aceito = c.delete(f"/api/videos/{na_fila['id']}", params={"lixeira": True})
        claude.liberar.set()
        fila = c.get("/api/fila").json()["itens"]

    assert recusado.status_code == 409 and "Roteiro" in recusado.json()["detail"]
    assert aceito.status_code == 200
    assert all(i["video"] != "B" for i in fila)


def test_apagar_o_canal_trazido_deixa_trazer_de_novo(painel, tmp_path):
    from tests.servidor.test_migracao import trazer
    from tests.servidor.test_migracao import origem as _origem  # noqa: F401
    import shutil
    from tests.servidor.test_migracao import REFERENCIA
    raiz = tmp_path / "Desktop" / "Videos Dark Tavares" / "Canal 2 - Roma em Mapas" / "Short 01 - Piratas"
    raiz.mkdir(parents=True)
    for nome in ("projeto.json", "roteiro.md"):
        shutil.copy2(REFERENCIA / "Short 01 - Piratas" / nome, raiz / nome)
    perfil = criar_perfil(painel)
    trazer(painel, perfil, tmp_path / "Desktop" / "Videos Dark Tavares")
    canal = painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"][0]["canais"][0]

    painel.cliente.delete(f"/api/canais/{canal['id']}", params={"lixeira": True})

    assert painel.cliente.get(f"/api/perfis/{perfil['id']}/trazer-roma-em-mapas").json()["oferecer"] is True
