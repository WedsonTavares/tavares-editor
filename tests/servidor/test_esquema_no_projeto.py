"""Tarefa 56: a validação do painel conhece o esquema (o funcionamento desenhado e animado) e explica o erro em português,
antes de gastar tempo de render."""
import json

import pytest

from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar

VOZ = {"perfil": "7de80535", "nome": "IA", "idioma": "pt"}
BOM = {"tipo": "esquema", "titulo": "A PLANTA DO COLISEU", "em": ":planta", "partes": [
    {"forma": "elipse", "centro": [0.5, 0.5], "raios": [0.46, 0.44], "material": "pedra"},
    {"forma": "anel", "centro": [0.5, 0.5], "raios": [0.46, 0.44], "n": 80, "em": ":portas", "destacar": [1, 21]},
    {"forma": "caixa", "caixa": [0.03, 0.8, 0.27, 0.97], "material": "papel", "rotulo": "XXIII", "pulsar": ":portas"},
    {"forma": "linha", "pontos": [[0.27, 0.86], [0.45, 0.72]], "ponta": True, "cor": "#2e2219"},
    {"forma": "icone", "icone": "person", "pos": [0.5, 0.5]},
    {"forma": "texto", "texto": "76 NUMERADAS", "pos": [0.5, 0.05]}],
    "fluxos": [{"radial": {"centro": [0.5, 0.5], "de": [0.2, 0.17], "para": [0.47, 0.45], "caminhos": 20}, "uma_vez": True},
               {"pontos": [[0.1, 0.1], [0.4, 0.4]], "n": 5}]}


def validar(tmp_path, esquema):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Coliseu", "cenas": [
        {"id": "S01", "texto": "Na planta, as portas fazem a volta inteira.", "camera": [12.49, 41.89, 3.0],
         "elementos": [esquema]}]}, ensure_ascii=False), encoding="utf-8")
    return validar_e_completar(arquivo, VOZ, "17_Coliseu.mp4")


def test_o_esquema_bem_feito_passa(tmp_path):
    projeto = validar(tmp_path, BOM)

    assert projeto["cenas"][0]["elementos"][0]["tipo"] == "esquema"


@pytest.mark.parametrize("mudanca, trecho", [
    ({"partes": [{"forma": "estrela", "centro": [0.5, 0.5]}]}, "forma 'estrela'"),
    ({"partes": [{"forma": "elipse", "centro": [0.5, 0.5], "raios": [0.4, 0.3], "material": "marmore"}]}, "material 'marmore'"),
    ({"partes": [{"forma": "caixa", "caixa": [0.5, 0.5, 0.2, 0.9]}]}, "caixa"),
    ({"partes": [{"forma": "linha", "pontos": [[0.1, 0.1], [1.4, 0.5]]}]}, "de 0 a 1"),
    ({"partes": [], "fluxos": []}, "precisa de \"partes\""),
    ({"fluxos": [{"n": 4}]}, "fluxo precisa"),
    ({"partes": [{"forma": "texto", "pos": [0.5, 0.5]}]}, "do \"texto\""),
    ({"partes": [{"forma": "elipse", "centro": [0.5, 0.5], "raios": [0.4, 0.3], "em": "S09:portas"}]}, "S09"),
])
def test_o_esquema_errado_diz_o_que_falta(tmp_path, mudanca, trecho):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, {**BOM, **mudanca})

    assert trecho in str(e.value)
