"""Tarefa 41: o painel deixa a marca d'água do canal na pasta do vídeo antes de cada desenho, para o motor gravar na imagem.

O @ do canal vem do link que você guardou no Placar ("Guardar o canal"); sem o link, vai o nome do canal."""
import json
from pathlib import Path

from servidor import marca_dagua
from tests.servidor.apoio import CHAVE_BOA, cliente
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro
from tests.servidor.test_quadro_chave import painel_do_mapa


def ate_o_quadro_chave_pronto(c, canal) -> dict:
    video = criar_video(c, canal)
    rodar_roteiro(c, video)
    c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
    esperar(c, video, 7, "esperando_aprovacao")
    return video


def marca_do_video(video) -> dict:
    return json.loads((Path(video["pasta"]) / "marca-dagua.json").read_text(encoding="utf-8"))


def test_o_quadro_chave_leva_o_arroba_do_canal_guardado_no_placar(tmp_path):
    app, _, motor = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        perfil = c.get("/api/perfis").json()[0]
        assert c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA}).status_code == 200
        assert c.put(f"/api/canais/{canal['id']}/youtube", json={"link": "https://www.youtube.com/@RomaEmMapas"}).status_code == 200
        video = ate_o_quadro_chave_pronto(c, canal)

    assert marca_do_video(video) == {"texto": "@RomaEmMapas"}
    assert any("--quadros" in a for _m, _p, a in motor.chamadas)  # o desenho veio depois da marca


def test_sem_o_link_do_canal_a_marca_e_o_nome_do_canal(tmp_path):
    app, *_ = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        video = ate_o_quadro_chave_pronto(c, criar_canal(c, tmp_path))

    assert marca_do_video(video) == {"texto": "Roma em Mapas"}


def test_o_arroba_sai_de_qualquer_jeito_de_escrever_o_link():
    assert marca_dagua.do_canal("https://www.youtube.com/@RomaEmMapas", "Roma em Mapas") == "@RomaEmMapas"
    assert marca_dagua.do_canal("youtube.com/@missao.paralela/shorts", "Missão Paralela") == "@missao.paralela"
    assert marca_dagua.do_canal("@romaemmapas", "Roma em Mapas") == "@romaemmapas"
    assert marca_dagua.do_canal("https://www.youtube.com/channel/UCWposIAGHtUgYGr7cTgX3vg", "Roma em Mapas") == "Roma em Mapas"
    assert marca_dagua.do_canal(None, "Missão Paralela") == "Missão Paralela"
