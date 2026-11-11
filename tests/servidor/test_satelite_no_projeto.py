"""Tarefa 53: o visual satélite no painel. O canal de mapa escolhe o visual (pergaminho ou satélite); o painel põe o tema no
projeto, e a validação aceita o mundo inteiro no satélite, o destaque de país e estado, e barra o que é só do pergaminho."""
import json

import pytest

from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal

VOZ = {"perfil": "7de80535", "nome": "IA", "idioma": "pt"}


def validar(tmp_path, camera, elementos=(), tema=None):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Brasil", "cenas": [
        {"id": "S01", "texto": "O Brasil é enorme.", "camera": camera, "elementos": list(elementos)}]}, ensure_ascii=False),
        encoding="utf-8")
    return validar_e_completar(arquivo, VOZ, "01_Brasil.mp4", tema)


def test_no_pergaminho_a_camera_fica_no_mediterraneo(tmp_path):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, [-53.0, -14.0, 1.2])

    assert "fora do mapa" in str(e.value) and "satélite" in str(e.value)


def test_no_satelite_vale_o_mundo_inteiro_e_o_painel_poe_o_tema(tmp_path):
    projeto = validar(tmp_path, [-53.0, -14.0, 1.2], [{"tipo": "destaque", "pais": "Brasil", "em": ":brasil"},
                                                       {"tipo": "destaque", "estado": "Bahia", "pais": "Brasil"}], tema="satelite")

    assert projeto["tema"] == "satelite"


@pytest.mark.parametrize("elemento, trecho", [
    ({"tipo": "destaque", "pais": "Atlântida"}, "Atlântida"),
    ({"tipo": "destaque", "estado": "Narnia", "pais": "Brasil"}, "Narnia"),
    ({"tipo": "zonas", "em": ":brasil"}, "só existe no visual pergaminho"),
])
def test_o_que_o_satelite_nao_tem_e_barrado(tmp_path, elemento, trecho):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, [-53.0, -14.0, 1.2], [elemento], tema="satelite")

    assert trecho in str(e.value)


def test_o_canal_escolhe_o_visual(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve", "projeto"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        r = c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "satelite"})
        invalido = c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "neon"})

    assert r.status_code == 200 and r.json()["tema_mapa"] == "satelite"
    assert invalido.status_code == 422


def test_o_pedido_do_quadro_chave_explica_o_satelite_so_quando_o_canal_escolhe():
    from servidor.etapas import Etapas
    satelite = Etapas._visual_do_mapa({"tema_mapa": "satelite"})

    assert "satélite" in satelite and "destaque" in satelite and "-180 a 180" in satelite
    assert Etapas._visual_do_mapa({"tema_mapa": None}) == "" and Etapas._visual_do_mapa({"tema_mapa": "pergaminho"}) == ""
