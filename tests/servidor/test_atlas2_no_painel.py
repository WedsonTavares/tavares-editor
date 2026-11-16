"""Tarefa 87, o Atlas 2.0 no painel (13/11). Pedido do Wedson: "crie um novo visual, Atlas 2.0 [...] não pode se perder
nesse novo visual nada do que tem o outro, SEO, tudo que já foi feito". O canal e o vídeo escolhem o Atlas 2.0 no mesmo
seletor dos outros visuais; tudo o que a validação aceita no Atlas vale nele; o pedido do quadro-chave tem o texto inteiro
do Atlas e uma nota do globo; o crédito da NASA vai na descrição como no Atlas."""
import json

import pytest

from servidor.etapas import Etapas
from servidor.projeto_mapa import ProjetoInvalido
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


# 116j (15/11): no Short do Atlas novo (o modo história), as frases do Atlas antigo saem do pedido (test_modo_historia); as
# regras de antes continuam no Atlas 2.0 fora do modo, o vídeo longo
ATLAS2_FORA_DO_MODO = {"tema_mapa": "atlas2", "formato": "longo"}


def test_o_pedido_do_atlas_2_tem_o_atlas_inteiro_e_a_nota_do_globo():
    atlas, atlas2 = Etapas._visual_do_mapa({"tema_mapa": "atlas"}), Etapas._visual_do_mapa(ATLAS2_FORA_DO_MODO)

    corpo = atlas.split(' O painel põe "tema"')[0]
    assert atlas2.startswith(corpo)  # as mesmas regras, palavra por palavra
    assert '"tema": "atlas2"' in atlas2 and "Atlas 2.0" in atlas2 and "gira com ele" in atlas2
    assert "Atlas 2.0" not in atlas  # o Atlas de antes não muda


def test_o_credito_da_nasa_vale_no_atlas_2(tmp_path):
    (tmp_path / "projeto.json").write_text(json.dumps({"tema": "atlas2", "cenas": []}), encoding="utf-8")

    assert Etapas._projeto_no_satelite(tmp_path)


# Tarefa 89, o passo 3: as animações do Short de referência, só no Atlas 2.0
ANIMACOES = [
    {"tipo": "contador", "valor": 400, "sufixo": " km", "legenda": "de costa", "pos": {"x": 260, "y": 900}, "em": ":Brasil",
     "dur": 1.2},
    {"tipo": "selo", "pais": "Bolívia", "nome": True, "em": ":Brasil"},
    {"tipo": "contorno", "pais": "Brasil", "em": ":Brasil", "dur": 1.0},
    {"tipo": "carimbo", "texto": "DIA DO MAR", "complemento": "23 DE MARÇO", "em": ":Espanha", "y": 520},
    {"tipo": "miniatura", "pais": "Brasil", "estados": ["Pernambuco", "Alagoas"], "texto": "≈ Pernambuco + Alagoas",
     "pos": {"x": 820, "y": 1050}, "em": ":Espanha"},
    {"tipo": "anel", "pos": [-69.3, -15.9], "em": ":Espanha"},
]


def erro_de(tmp_path, *elementos, tema="atlas2"):
    with pytest.raises(ProjetoInvalido) as e:
        validar_atlas(tmp_path, *elementos, tema=tema)
    return str(e.value)


def test_as_animacoes_novas_passam_no_atlas_2(tmp_path):
    projeto = validar_atlas(tmp_path, *ANIMACOES, tema="atlas2")

    assert [e["tipo"] for e in projeto["cenas"][0]["elementos"]] == [a["tipo"] for a in ANIMACOES]


@pytest.mark.parametrize("tema", ["atlas", "satelite"])  # o pergaminho só cobre o Mediterrâneo
def test_as_animacoes_novas_sao_so_do_atlas_2(tmp_path, tema):
    for animacao in ANIMACOES:
        assert "só do visual Atlas 2.0" in erro_de(tmp_path, animacao, tema=tema), (tema, animacao["tipo"])


def test_o_que_falta_em_cada_animacao_volta_em_portugues(tmp_path):
    assert "\"valor\"" in erro_de(tmp_path, {"tipo": "contador", "sufixo": " km"})
    assert "dur" in erro_de(tmp_path, {"tipo": "contador", "valor": 3, "dur": 9})
    assert "bandeira" in erro_de(tmp_path, {"tipo": "selo", "pais": "Atlântida"})
    assert "não existe" in erro_de(tmp_path, {"tipo": "contorno", "pais": "Atlântida"})
    assert "\"texto\"" in erro_de(tmp_path, {"tipo": "carimbo"})
    assert "no máximo 4" in erro_de(tmp_path, {"tipo": "miniatura", "pais": "Brasil",
                                                "estados": ["Pernambuco", "Alagoas", "Sergipe", "Bahia", "Ceará"]})
    assert "[longitude, latitude]" in erro_de(tmp_path, {"tipo": "anel", "pos": {"x": 100, "y": 100}})


def test_o_pedido_do_atlas_2_ensina_as_animacoes_novas():
    atlas, atlas2 = Etapas._visual_do_mapa({"tema_mapa": "atlas"}), Etapas._visual_do_mapa({"tema_mapa": "atlas2"})

    for tipo in ("contador", "selo", "contorno", "carimbo", "miniatura", "anel"):
        assert f'"{tipo}"' in atlas2 and f'"{tipo}"' not in atlas, tipo


# Tarefas 90 a 92: o título palavra por palavra, a voz no primeiro quadro e os 60 quadros por segundo
def test_o_atlas_2_sai_a_60_quadros_com_a_voz_no_primeiro_quadro(tmp_path):
    atlas2 = validar_atlas(tmp_path, tema="atlas2")
    atlas = validar_atlas(tmp_path, tema="atlas")

    assert (atlas2["fps"], atlas2["respiro_inicial"]) == (60, 0.0)
    assert (atlas["fps"], atlas["respiro_inicial"]) == (30, 0.3)  # o Atlas continua como era


def test_o_pedido_do_atlas_2_ensina_o_titulo_palavra_por_palavra():
    atlas, atlas2 = Etapas._visual_do_mapa({"tema_mapa": "atlas"}), Etapas._visual_do_mapa({"tema_mapa": "atlas2"})

    assert "palavra por palavra" in atlas2 and "palavra por palavra" not in atlas


# Tarefa 94: as regras de fala do Short de referência no roteiro do Atlas 2.0, depois das de sempre
def test_o_roteiro_do_atlas_2_ganha_o_ritmo_da_referencia_e_os_outros_nao():
    from servidor.etapas import PEDIDOS, ritmo_do_visual

    # tarefa 116g (15/11): o Atlas único; o Short do Atlas 2.0 segue o molde do Isso Virou História (o modo história)
    atlas2 = ritmo_do_visual({"tema_mapa": "atlas2", "estilo": "mapa"})
    assert "Isso Virou História" in atlas2 and "\"Mas\"" in atlas2
    for video in ({"tema_mapa": "atlas", "estilo": "mapa"}, {"tema_mapa": "satelite", "estilo": "mapa"},
                  {"tema_mapa": None, "estilo": "documentario"}):
        assert ritmo_do_visual(video) == ""
    assert "{ritmo_do_visual}" in (PEDIDOS / "roteiro.md").read_text(encoding="utf-8")


def test_o_pedido_do_quadro_chave_do_atlas_2_liga_a_fala_ao_desenho():
    atlas2 = Etapas._visual_do_mapa(ATLAS2_FORA_DO_MODO)

    assert "frase-guia" in atlas2 and "pergunta que religa" in atlas2 and "\"duvida\"" in atlas2
