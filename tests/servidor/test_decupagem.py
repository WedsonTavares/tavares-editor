"""Tarefa 22: a decupagem do meu material (etapa 7M, decisão Q38). O Claude lê as transcrições e a skill do canal e
propõe o roteiro de edição: o que fica, o que sai e por quê, a ordem e as cenas de apoio. Você aprova ou reprova."""
from pathlib import Path

import pytest
from PIL import Image

from tests.servidor.apoio import ClaudeFalso, cliente, montar, wav_mudo
from tests.servidor.test_fila_e_roteiro import CANAL, esperar, etapa
from tests.servidor.test_material import video_de_material


def ate_a_decupagem(c, tmp_path, canal: dict | None = None) -> dict:
    """Um vídeo de material com um áudio de 3 s e uma foto, já medido na 6M; a 7M entra na fila sozinha."""
    video = video_de_material(c, tmp_path, canal)
    pasta = Path(video["pasta"]) / "material"
    wav_mudo(pasta / "audios" / "abertura.wav", segundos=3.0)
    Image.new("RGB", (1200, 800), "white").save(pasta / "fotos" / "coliseu.jpg")
    c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
    c.post("/api/fila/retomar")
    esperar(c, video, 6, "concluida", limite=20)
    return video


def test_a_7m_entra_depois_da_6m_e_propoe_o_roteiro_de_edicao(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)
        esperar(c, video, 7, "esperando_aprovacao", limite=15)
        decupagem = c.get(f"/api/videos/{video['id']}/decupagem").json()

    pedido = claude.chamadas[0].texto
    assert "material/transcricoes" in pedido and "audios/abertura.wav" in pedido and "Roma em Mapas" in pedido
    assert 'Formato do vídeo: "vertical"' in pedido and "roteiro-de-edicao.json" in pedido
    assert [t["id"] for t in decupagem["trechos"]] == ["T01", "T02"]
    assert decupagem["trechos"][0]["texto"] == "Cheguei em Roma hoje."  # o que é dito no trecho, pela transcrição da 6M
    assert decupagem["total"] == 4.5 and decupagem["cortes"][0]["motivo"] == "silêncio"


@pytest.mark.parametrize("cenario, achado", [("decupagem_invalida", "T01"), ("decupagem_longo", "formato")])
def test_roteiro_de_edicao_invalido_ou_no_formato_errado_falha_com_o_motivo(tmp_path, cenario, achado):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=[cenario]))
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)
        falhou = esperar(c, video, 7, "falhou", limite=15)

    assert achado in falhou["mensagem"], falhou["mensagem"]


def test_reprovar_refaz_com_o_pedido_e_guarda_a_versao_anterior(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)
        espera = esperar(c, video, 7, "esperando_aprovacao", limite=15)
        c.post(f"/api/etapas/{espera['id']}/reprovar", json={"comentario": "Comece pela foto do Coliseu."})
        c.post(f"/api/etapas/{espera['id']}/rodar")
        esperar(c, video, 7, "esperando_aprovacao", limite=15)
        aprovada = c.post(f"/api/etapas/{espera['id']}/aprovar")

        assert aprovada.status_code == 200 and etapa(c, video, 8)["estado"] != "bloqueada"  # libera o quadro-chave
    assert "Comece pela foto do Coliseu." in claude.chamadas[-1].texto
    assert list((Path(video["pasta"]) / "versoes").rglob("roteiro-de-edicao.json"))


def test_cortes_verticais_so_no_longo_e_marcados_na_decupagem(tmp_path):
    from tests.servidor.test_documentario import CANAL_DOC
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "História"}).json()
        vertical = video_de_material(c, tmp_path, c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json())
        recusada = c.put(f"/api/videos/{vertical['id']}/material/opcoes", json={"cortes_verticais": True})
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL_DOC).json()
        video = video_de_material(c, tmp_path, canal)
        marcada = c.put(f"/api/videos/{video['id']}/material/opcoes", json={"cortes_verticais": True})
        assert c.get(f"/api/videos/{video['id']}/material").json()["opcoes"] == {"cortes_verticais": True, "pode_cortes_verticais": True}
        pasta = Path(video["pasta"]) / "material"
        wav_mudo(pasta / "audios" / "abertura.wav", segundos=3.0)
        Image.new("RGB", (1200, 800), "white").save(pasta / "fotos" / "coliseu.jpg")
        c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
        c.post("/api/fila/retomar")
        esperar(c, video, 7, "esperando_aprovacao", limite=20)
        decupagem = c.get(f"/api/videos/{video['id']}/decupagem").json()

    assert recusada.status_code == 409 and marcada.status_code == 200
    assert "Cortes verticais" in claude.chamadas[-1].texto and 'Formato do vídeo: "longo"' in claude.chamadas[-1].texto
    assert decupagem["verticais"] == [{"id": "V01", "titulo": "A chegada em Roma", "trechos": ["T01"]}]


# ------------------------------------------------------------------ revisão em dois eixos da tarefa 22

def test_pedir_so_a_legenda_na_conversa_muda_so_a_legenda(tmp_path):
    """Pedido do Wedson: a legenda segue o padrão e só muda quando ele pede, pela Conversa, naquele vídeo. A correção
    parte do roteiro aprovado: os trechos e os cortes ficam como estavam."""
    claude = ClaudeFalso(cenarios=["decupagem", "decupagem_so_legenda"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)
        espera = esperar(c, video, 7, "esperando_aprovacao", limite=15)
        antes = c.get(f"/api/videos/{video['id']}/decupagem").json()
        assert antes["legenda"] == "padrão"
        r = c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Legenda verde, uma palavra por vez.",
                                                              "etapa_id": espera["id"]})
        assert r.status_code == 202, r.text
        esperar(c, video, 7, "esperando_aprovacao", limite=15)
        depois = c.get(f"/api/videos/{video['id']}/decupagem").json()

    pedido = claude.chamadas[-1].texto
    assert "Legenda verde, uma palavra por vez." in pedido and "mude só o que" in pedido
    assert depois["trechos"] == antes["trechos"] and depois["cortes"] == antes["cortes"]
    assert "#22CC55" in depois["legenda"] and "1 palavra por vez" in depois["legenda"]


def test_o_pedido_leva_a_skill_do_canal_e_a_da_fabrica(tmp_path):
    from servidor import skill_do_canal
    from tests.servidor.test_fila_e_roteiro import criar_canal
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        skill_do_canal.instalar(Path(canal["pasta"]), canal["nome"], "## Gancho\n\n- O número vem no primeiro segundo.", "teste")
        video = ate_a_decupagem(c, tmp_path, canal)
        esperar(c, video, 7, "esperando_aprovacao", limite=15)

    pedido = claude.chamadas[0].texto
    assert "O número vem no primeiro segundo." in pedido and "fabrica-videos-dark" in pedido


def test_decupagem_sem_o_porque_e_recusada(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["decupagem_sem_motivo"]))
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)
        falhou = esperar(c, video, 7, "falhou", limite=15)

    assert "por que" in falhou["mensagem"] and "T02" in falhou["mensagem"]


def test_material_novo_sem_medir_barra_a_decupagem(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)
        espera = esperar(c, video, 7, "esperando_aprovacao", limite=15)
        wav_mudo(Path(video["pasta"]) / "material" / "audios" / "nova.wav")  # chegou depois da 6M
        c.post(f"/api/etapas/{espera['id']}/refazer")
        c.post(f"/api/etapas/{espera['id']}/rodar")
        falhou = esperar(c, video, 7, "falhou", limite=15)

    assert "6M" in falhou["mensagem"] and "audios/nova.wav" in falhou["mensagem"]
