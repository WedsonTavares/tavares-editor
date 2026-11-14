"""Tarefa 97: a rede de segurança dos Shorts. O 3.0 (o vídeo longo deitado) mexe no motor do mapa: o tamanho e o meio da
tela passam a vir do formato. O Wedson pediu: "n deve mexer no que já tá bom aqui". O teste monta um Short de teste em
cada visual (o pergaminho, o satélite, o Atlas e o Atlas 2.0) com o motor de agora e com o motor de antes do 3.0 (o commit
de referência, tirado do Git), e os quadros têm de sair idênticos, pixel por pixel, em 1080x1920. Uma mudança pedida de
propósito no Short troca o commit de referência (tests/motores/controle)."""
import numpy as np
import pytest

from tests.motores.controle import INSTANTES, TEMAS, motor_de_agora, motor_de_referencia, quadros

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def motores():
    return motor_de_agora(), motor_de_referencia()


@pytest.mark.parametrize("tema", TEMAS)
def test_o_short_desenha_o_mesmo_de_antes_do_3_0(motores, tema):
    agora, antes = motores
    for t, a, b in zip(INSTANTES, quadros(agora, tema), quadros(antes, tema)):
        assert a.size == (1080, 1920)
        diferentes = int(np.count_nonzero(np.asarray(a) != np.asarray(b)))
        assert diferentes == 0, f"{tema}, {t} s: {diferentes} valores de pixel mudaram"
