"""13/11, pedido do Wedson: "podemos lançar animações nos bonequinhos quando for usar, por exemplo raiva, choro, joinha,
alegria"; ao aprovar: "sim, mas sem exagero, o suficiente para dar emoção". O painel aceita "emocao" na figurinha (as
mesmas do motor), confere a cena de "emocao_em" e o pedido do Atlas diz quando usar: só onde a fala pede, uma por cena."""
import importlib.util

import pytest

from servidor import projeto_mapa
from servidor.etapas import Etapas
from servidor.projeto_mapa import ProjetoInvalido
from servidor.troca_de_fala import avisos_de_sincronia
from tests.motores.conftest import MOTOR_MAPA
from tests.servidor.test_figurinhas_no_projeto import DESENHO, FIGURINHA, validar

BRAVO = {**DESENHO, "gerar": "a cartoon French flag character with eyes, angry", "emocao": "raiva", "emocao_em": ":chile"}


def test_a_figurinha_com_emocao_passa_no_atlas(tmp_path):
    projeto = validar(tmp_path, BRAVO, {**FIGURINHA, "emocao": "alegria"})

    assert [e.get("emocao") for e in projeto["cenas"][0]["elementos"]] == ["raiva", "alegria"]


@pytest.mark.parametrize("elemento", [
    {**BRAVO, "emocao": "furia"},
    {"tipo": "icone", "nome": "crown", "pos": [-70.0, -50.0], "emocao": "raiva"},
])
def test_a_emocao_errada_diz_quais_existem(tmp_path, elemento):
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, elemento)

    assert "raiva, choro, alegria, joinha, susto, duvida" in str(erro.value)


def test_a_palavra_da_emocao_aponta_para_uma_cena_que_existe(tmp_path):
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, {**BRAVO, "emocao_em": "S09:chile"})

    assert "emocao_em 'S09:chile'" in str(erro.value)


def test_trocar_a_fala_avisa_a_emocao_que_ficou_sem_palavra():
    projeto = {"cenas": [{"id": "S01", "texto": "Ele andou até a Inglaterra.", "elementos": [BRAVO]}]}

    assert any('":chile"' in a and "fora de sincronia" in a for a in avisos_de_sincronia(projeto, "S01"))


def test_o_painel_e_o_motor_conhecem_as_mesmas_emocoes():
    spec = importlib.util.spec_from_file_location("motor_emocoes_lista", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)

    assert tuple(motor.EMOCOES) == projeto_mapa.EMOCOES


def test_o_pedido_do_atlas_pede_a_emocao_so_onde_a_fala_pede():
    atlas = Etapas._visual_do_mapa({"tema_mapa": "atlas"})

    assert "\"emocao\"" in atlas and "\"emocao_em\"" in atlas
    assert "só onde a fala pede" in atlas and "no máximo uma emoção por cena" in atlas
    assert "\"emocao\"" not in Etapas._visual_do_mapa({"tema_mapa": "satelite"})
