"""Tarefa 60: os textos do GeoGlobeTales no visual Atlas (a etiqueta, o alfinete com bandeira e o texto na linha). Só valem
no Atlas: o Roma em Mapas (satélite ou pergaminho) não muda, e a validação explica o erro em português."""
import json

import pytest

from servidor.etapas import Etapas
from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar

VOZ = {"perfil": "4733a968", "nome": "Voz Lupa no Mapa", "idioma": "pt"}
ETIQUETA = {"tipo": "etiqueta", "texto": "27 anos", "complemento": "andando", "pos": [-60.0, -10.0], "em": ":anos"}
ALFINETE = {"tipo": "rotulo", "texto": "Lima", "bandeira": "Peru", "pos": [-77.03, -12.05]}
NA_LINHA = {"tipo": "linha", "pontos": [[-72.5, -42.0], [-70.5, -22.0], [-79.5, -4.0]], "texto": "Rodovia Pan-Americana"}


def validar(tmp_path, *elementos, tema="atlas"):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Andarilho", "cenas": [
        {"id": "S01", "texto": "Foram 27 anos andando pela estrada até Lima.", "camera": [-68.0, -12.0, 1.0],
         "elementos": list(elementos)}]}, ensure_ascii=False), encoding="utf-8")
    return validar_e_completar(arquivo, VOZ, "01_Andarilho.mp4", tema)


def test_os_textos_do_atlas_passam_no_atlas(tmp_path):
    so_letras = {**NA_LINHA, "texto": "LOOOOONGO", "so_texto": True}

    projeto = validar(tmp_path, ETIQUETA, ALFINETE, NA_LINHA, so_letras)

    assert [e["tipo"] for e in projeto["cenas"][0]["elementos"]] == ["etiqueta", "rotulo", "linha", "linha"]


@pytest.mark.parametrize("elemento, trecho", [
    (ETIQUETA, "a etiqueta é só do visual Atlas"),
    (ALFINETE, "o alfinete com bandeira é só do visual Atlas"),
    (NA_LINHA, "o texto na linha é só do visual Atlas"),
])
def test_fora_do_atlas_os_textos_dele_sao_recusados(tmp_path, elemento, trecho):
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, elemento, tema="satelite")

    assert trecho in str(erro.value)


def test_o_rotulo_e_a_linha_de_sempre_continuam_valendo_no_satelite(tmp_path):
    rotulo = {"tipo": "rotulo", "texto": "LIMA", "pos": [-77.03, -12.05]}
    linha = {"tipo": "linha", "pontos": [[-72.5, -42.0], [-79.5, -4.0]]}

    projeto = validar(tmp_path, rotulo, linha, tema="satelite")

    assert len(projeto["cenas"][0]["elementos"]) == 2


@pytest.mark.parametrize("elemento, trecho", [
    ({**ETIQUETA, "texto": ""}, "precisa de \"texto\""),
    ({**ALFINETE, "bandeira": "Atlântida"}, "a bandeira de 'Atlântida' não existe"),
    ({**NA_LINHA, "texto": None, "so_texto": True}, "\"so_texto\" precisa"),
])
def test_o_texto_do_atlas_errado_diz_o_que_falta(tmp_path, elemento, trecho):
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, elemento)

    assert trecho in str(erro.value)


def test_so_o_pedido_do_atlas_ensina_os_textos_dele():
    atlas = Etapas._visual_do_mapa({"tema_mapa": "atlas"})
    satelite = Etapas._visual_do_mapa({"tema_mapa": "satelite"})

    assert "\"etiqueta\"" in atlas and "\"bandeira\"" in atlas and "\"so_texto\"" in atlas
    assert "etiqueta" not in satelite and "bandeira" not in satelite


ROTA = {"tipo": "linha", "pontos": [[-72.5, -42.0], [-70.5, -22.0], [-79.5, -4.0]], "seguir": True, "dur": 3.0}


def test_a_camera_que_segue_a_linha_passa_no_atlas(tmp_path):
    projeto = validar(tmp_path, ROTA, {**ROTA, "seguir": 1.5})

    assert [e.get("seguir") for e in projeto["cenas"][0]["elementos"]] == [True, 1.5]


@pytest.mark.parametrize("elemento, tema, trecho", [
    (ROTA, "satelite", "a câmera que segue a linha é só do visual Atlas"),
    ({**ROTA, "pontos": [{"x": 100, "y": 200}, {"x": 900, "y": 1500}]}, "atlas", "pontos do mapa"),
    ({**ROTA, "seguir": 20}, "atlas", "de 1 a 8"),
])
def test_a_camera_que_segue_errada_diz_o_que_falta(tmp_path, elemento, tema, trecho):
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, elemento, tema=tema)

    assert trecho in str(erro.value)


def test_o_pedido_do_atlas_ensina_a_camera_que_segue_e_o_satelite_nao():
    assert "\"seguir\"" in Etapas._visual_do_mapa({"tema_mapa": "atlas"})
    assert "seguir" not in Etapas._visual_do_mapa({"tema_mapa": "satelite"})


@pytest.mark.parametrize("elemento, trecho", [
    ({"tipo": "pergaminho", "texto": "A REGRA"}, "use o \"cartao\""),
    ({"tipo": "medalhao", "texto": "KARL", "icone": "person"}, "use o \"retrato\""),
])
def test_no_atlas_o_papel_antigo_vira_cartao_e_retrato(tmp_path, elemento, trecho):
    """Tarefa 62: o pergaminho e o medalhão são do visual antigo; no Atlas, a IA troca pelo cartão e pelo retrato."""
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, elemento)

    assert trecho in str(erro.value)


def test_o_brilho_passa_no_atlas_e_fica_fora_do_satelite(tmp_path):
    """Tarefa 62: o halo do GeoGlobeTales no ícone, na linha e no país pintado; só no Atlas, em #RRGGBB."""
    icone = {"tipo": "icone", "icone": "cross-mark", "pos": [-77.6, 8.0], "brilho": "#ff283c", "pulsar": True}

    assert validar(tmp_path, icone)["cenas"][0]["elementos"][0]["brilho"] == "#ff283c"
    with pytest.raises(ProjetoInvalido) as fora:
        validar(tmp_path, icone, tema="satelite")
    with pytest.raises(ProjetoInvalido) as torto:
        validar(tmp_path, {**icone, "brilho": "vermelho"})

    assert "o brilho é só do visual Atlas" in str(fora.value)
    assert "brilho 'vermelho'" in str(torto.value)


def test_o_pedido_do_atlas_ensina_o_brilho_e_o_satelite_nao():
    assert "\"brilho\"" in Etapas._visual_do_mapa({"tema_mapa": "atlas"})
    assert "\"brilho\"" not in Etapas._visual_do_mapa({"tema_mapa": "satelite"})  # o destaque já tinha "com brilho"


@pytest.mark.parametrize("cartao, tema, trecho", [
    (True, "satelite", "o cartão 3D é só do visual Atlas"),
    ({"dur": 9}, "atlas", "cartao_3d é true ou"),
])
def test_o_cartao_3d_so_no_atlas_e_com_tempo_certo(tmp_path, cartao, tema, trecho):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "X", "cenas": [{"id": "S01", "texto": "Vamos dar uma olhada.", "cartao_3d": cartao,
                                                            "camera": [-58.0, -20.0, 1.2], "elementos": []}]}), encoding="utf-8")
    with pytest.raises(ProjetoInvalido) as erro:
        validar_e_completar(arquivo, VOZ, "01_X.mp4", tema)

    assert trecho in str(erro.value)


def test_o_pedido_do_atlas_abre_assunto_novo_pelo_globo_e_ensina_a_neblina():
    """13/11: o cartão 3D saiu (pedido do Wedson: "ao invés dele, o globo continua girando"); o assunto novo abre pela volta
    no globo."""
    atlas = Etapas._visual_do_mapa({"tema_mapa": "atlas"})

    assert "cartao_3d" not in atlas and "\"fumaca\"" in atlas
    assert "assunto novo, a cena pode começar com a volta pelo globo" in atlas
    assert "cartao_3d" not in Etapas._visual_do_mapa({"tema_mapa": "satelite"})
