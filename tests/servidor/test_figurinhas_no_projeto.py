"""Tarefa 61a: a validação do painel conhece a figurinha e o retrato do GeoGlobeTales. Só valem no Atlas (o Roma em Mapas
não muda) e o erro sai em português, antes de gastar tempo de render."""
import json

import pytest

from servidor.etapas import Etapas
from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar

VOZ = {"perfil": "4733a968", "nome": "Voz Lupa no Mapa", "idioma": "pt"}
FIGURINHA = {"tipo": "figurinha", "imagem": "File:Karl Bushby 2014.jpg", "pos": [-70.0, -50.0], "nome": "Karl Bushby",
             "fala": "Só volto para casa a pé"}
DESENHO = {"tipo": "figurinha", "gerar": "a cartoon red chili pepper, 3D render, plain white background", "pos": {"x": 540, "y": 900},
           "entrada_tipo": "desliza", "de_lado": "direita"}
RETRATO = {"tipo": "retrato", "imagem": "Karl Bushby 2014.jpg", "pos": [-70.0, -50.0], "forma": "hexagono",
           "caminho": [[-70.0, -50.0], [-75.0, -10.0]], "andar": {"em": ":andou", "dur": 2.0}}


def validar(tmp_path, *elementos, tema="atlas"):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Andarilho", "cenas": [
        {"id": "S01", "texto": "Ele andou do sul do Chile até a Inglaterra.", "camera": [-68.0, -30.0, 1.0],
         "elementos": list(elementos)}]}, ensure_ascii=False), encoding="utf-8")
    return validar_e_completar(arquivo, VOZ, "01_Andarilho.mp4", tema)


def test_a_figurinha_e_o_retrato_passam_no_atlas(tmp_path):
    projeto = validar(tmp_path, FIGURINHA, DESENHO, RETRATO)

    assert [e["tipo"] for e in projeto["cenas"][0]["elementos"]] == ["figurinha", "figurinha", "retrato"]


@pytest.mark.parametrize("elemento", [FIGURINHA, RETRATO])
def test_fora_do_atlas_sao_recusados(tmp_path, elemento):
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, elemento, tema="satelite")

    assert "só do visual Atlas" in str(erro.value)


@pytest.mark.parametrize("elemento, trecho", [
    ({"tipo": "figurinha", "pos": [-70.0, -50.0]}, "precisa de \"imagem\""),
    ({**FIGURINHA, "gerar": "a chili pepper"}, "ou \"imagem\" ou \"gerar\""),
    ({**DESENHO, "gerar": "uma pimenta vermelha de desenho"}, "em inglês"),
    ({**DESENHO, "entrada_tipo": "voa"}, "entrada_tipo 'voa'"),
    ({**RETRATO, "forma": "estrela"}, "forma 'estrela'"),
    ({**RETRATO, "caminho": [[-70.0, -50.0]]}, "caminho"),
    ({**FIGURINHA, "fala": 3}, "fala"),
])
def test_a_figurinha_errada_diz_o_que_falta(tmp_path, elemento, trecho):
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, elemento)

    assert trecho in str(erro.value)


def test_so_o_pedido_do_atlas_ensina_as_figurinhas():
    atlas = Etapas._visual_do_mapa({"tema_mapa": "atlas"})
    satelite = Etapas._visual_do_mapa({"tema_mapa": "satelite"})

    assert "\"figurinha\"" in atlas and "\"retrato\"" in atlas and "\"gerar\"" in atlas
    assert "figurinha" not in satelite
