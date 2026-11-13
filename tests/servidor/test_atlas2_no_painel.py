"""Tarefa 87, o Atlas 2.0 no painel (13/11). Pedido do Wedson: "crie um novo visual, Atlas 2.0 [...] não pode se perder
nesse novo visual nada do que tem o outro, SEO, tudo que já foi feito". O canal e o vídeo escolhem o Atlas 2.0 no mesmo
seletor dos outros visuais; tudo o que a validação aceita no Atlas vale nele; o pedido do quadro-chave tem o texto inteiro
do Atlas e uma nota do globo; o crédito da NASA vai na descrição como no Atlas."""
import json

from servidor.etapas import Etapas
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_atlas_no_projeto import validar as validar_atlas
from tests.servidor.test_figurinhas_no_projeto import DESENHO, FIGURINHA, RETRATO
from tests.servidor.test_figurinhas_no_projeto import validar as validar_figurinha
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video


def test_o_canal_e_o_video_escolhem_o_atlas_2(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso())
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        r = c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas2"})
        so_dele = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Bolívia", "visual": "atlas2"})
        c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})
        outro = criar_video(c, canal, "Lago")

    assert r.status_code == 200 and r.json()["tema_mapa"] == "atlas2"
    assert so_dele.status_code == 201 and so_dele.json()["tema_proprio"] == "atlas2"
    assert outro["tema_proprio"] is None  # o padrão continua o do canal


def test_o_que_vale_no_atlas_vale_no_atlas_2(tmp_path):
    projeto = validar_figurinha(tmp_path, FIGURINHA, DESENHO, RETRATO, tema="atlas2")

    assert projeto["tema"] == "atlas2"
    assert [e["tipo"] for e in projeto["cenas"][0]["elementos"]] == ["figurinha", "figurinha", "retrato"]
    pintado = validar_atlas(tmp_path, {"tipo": "pintar", "paises": ["Brasil"], "cor": "#3fbf3f"},
                            {"tipo": "etiqueta", "texto": "27 anos", "pos": [-52.0, -12.0]}, tema="atlas2")
    assert [e["tipo"] for e in pintado["cenas"][0]["elementos"]] == ["pintar", "etiqueta"]


def test_o_pedido_do_atlas_2_tem_o_atlas_inteiro_e_a_nota_do_globo():
    atlas, atlas2 = Etapas._visual_do_mapa({"tema_mapa": "atlas"}), Etapas._visual_do_mapa({"tema_mapa": "atlas2"})

    corpo = atlas.split(' O painel põe "tema"')[0]
    assert atlas2.startswith(corpo)  # as mesmas regras, palavra por palavra
    assert '"tema": "atlas2"' in atlas2 and "Atlas 2.0" in atlas2 and "gira com ele" in atlas2
    assert "Atlas 2.0" not in atlas  # o Atlas de antes não muda


def test_o_credito_da_nasa_vale_no_atlas_2(tmp_path):
    (tmp_path / "projeto.json").write_text(json.dumps({"tema": "atlas2", "cenas": []}), encoding="utf-8")

    assert Etapas._projeto_no_satelite(tmp_path)
