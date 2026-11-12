"""Tarefa 59: o visual Atlas (o satélite com os países pintados do GeoGlobeTales, que o Lupa no Mapa modela). Pedido do
Wedson em 11/11: um modo novo no seletor, só para esse canal; o Roma em Mapas, no satélite, não muda. O "pintar" só vale
no Atlas, e a validação explica o erro em português antes de gastar tempo de render."""
import json

import pytest

from servidor.etapas import Etapas
from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal

VOZ = {"perfil": "4733a968", "nome": "Voz Lupa no Mapa", "idioma": "pt"}
BOM = {"tipo": "pintar", "pais": "Brasil", "cor": "#3fbf3f", "em": ":brasil", "fica": True,
       "eventos": [{"tipo": "cor", "em": ":laranja", "cor": "#e07b1a", "dur": 0.6}]}


def validar(tmp_path, *elementos, tema="atlas"):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Brasil", "cenas": [
        {"id": "S01", "texto": "O Brasil é verde no mapa, e a Espanha vira laranja depois.", "camera": [-52.0, -12.0, 1.0],
         "elementos": list(elementos)}]}, ensure_ascii=False), encoding="utf-8")
    return validar_e_completar(arquivo, VOZ, "01_Brasil.mp4", tema)


def test_o_canal_escolhe_o_atlas_no_seletor(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso())
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        r = c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})

    assert r.status_code == 200 and r.json()["tema_mapa"] == "atlas"


def test_a_pintura_bem_feita_passa_no_atlas(tmp_path):
    vizinhos = {"tipo": "pintar", "paises": ["Argentina", "Chile", "Peru"], "escalonar": 0.3, "de": [-58.0, -34.0],
                "cor": "#e07b1a", "rotulo": False, "opacidade": 0.9}
    estados = {"tipo": "pintar", "estados": ["Bahia", "Minas Gerais"], "pais": "Brasil", "rotulo": "NORDESTE E SUDESTE"}

    projeto = validar(tmp_path, BOM, vizinhos, estados)

    assert projeto["tema"] == "atlas"
    assert [e["tipo"] for e in projeto["cenas"][0]["elementos"]] == ["pintar", "pintar", "pintar"]


@pytest.mark.parametrize("tema", ["satelite", "pergaminho"])
def test_fora_do_atlas_a_pintura_e_recusada(tmp_path, tema):
    """O Roma em Mapas (satélite ou pergaminho) não pinta: se a IA tentar, a validação manda usar o destaque."""
    camera = [-52.0, -12.0, 1.0] if tema == "satelite" else [12.5, 41.9, 1.0]
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "X", "cenas": [{"id": "S01", "texto": "O Brasil no mapa.", "camera": camera,
                                                            "elementos": [BOM]}]}, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ProjetoInvalido) as erro:
        validar_e_completar(arquivo, VOZ, "01_X.mp4", tema)

    assert "Atlas" in str(erro.value) and "destaque" in str(erro.value)


@pytest.mark.parametrize("mudanca, trecho", [
    ({"pais": "Brasilândia"}, "Brasilândia"),
    ({"pais": None}, "precisa de \"pais\""),
    ({"pais": None, "paises": "Brasil"}, "lista"),
    ({"de": [-40.0]}, "\"de\""),
    ({"eventos": [{"tipo": "piscar", "em": ":brasil"}]}, "evento"),
    ({"eventos": [{"tipo": "cor", "em": ":brasil"}]}, "evento"),
    ({"opacidade": 2}, "opacidade"),
    ({"escalonar": -1}, "escalonar"),
])
def test_a_pintura_errada_diz_o_que_falta(tmp_path, mudanca, trecho):
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, {**BOM, **mudanca})

    assert trecho in str(erro.value)


def test_so_o_pedido_do_atlas_ensina_a_pintar():
    atlas = Etapas._visual_do_mapa({"tema_mapa": "atlas"})
    satelite = Etapas._visual_do_mapa({"tema_mapa": "satelite"})

    assert "\"pintar\"" in atlas and "\"tema\": \"atlas\"" in atlas and "-180 a 180" in atlas
    assert "pintar" not in satelite and "\"tema\": \"satelite\"" in satelite  # o Roma em Mapas não muda


def test_o_pais_que_muda_de_lugar_passa_e_o_errado_volta(tmp_path):
    """Tarefa 62: o evento "mover" leva o país até o ponto "para" no tamanho real (o Chile de Londres a Bagdá)."""
    mover = {**BOM, "eventos": [{"tipo": "mover", "em": ":laranja", "para": [10.0, 45.0], "girar": 30, "dur": 1.8}]}

    assert validar(tmp_path, mover)["cenas"][0]["elementos"][0]["eventos"][0]["tipo"] == "mover"
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, {**BOM, "eventos": [{"tipo": "mover", "em": ":laranja"}]})
    assert "\"para\" [longitude, latitude]" in str(erro.value)


def test_no_atlas_os_navios_passam_mesmo_sem_o_icone_na_lista(tmp_path):
    """Tarefa 68: no Atlas, o ícone de barco vira um navio desenhado (caravela, cargueiro, pesqueiro ou veleiro); o
    cargueiro e o veleiro não existem como ícone, mas existem como navio. No satélite (o Roma em Mapas), continuam
    recusados."""
    navios = [{"tipo": "icone", "icone": nome, "pos": [-40.0, -20.0], "em": "S01"}
              for nome in ("caravel", "cargo-ship", "fishing-boat", "sailboat")]
    navios[1]["mover"] = {"em": "S01+0.5", "para": [-20.0, -20.0], "dur": 2.0}

    assert len(validar(tmp_path, *navios)["cenas"][0]["elementos"]) == 4
    with pytest.raises(ProjetoInvalido) as erro:
        validar(tmp_path, navios[1], tema="satelite")
    assert "cargo-ship" in str(erro.value)
