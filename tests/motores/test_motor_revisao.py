"""Tarefa 33: o modo --revisao do motor do mapa. Desenha cada cena em folhas de contato e mede o que estraga o vídeo
(painéis que se cobrem, elemento fora de sincronia, régua que não se lê, painel que nunca sai), para a IA conferir o que
desenhou antes de você aprovar."""
import json

import pytest
from PIL import Image

from tests.motores.conftest import MOTOR_MAPA, VOZ, eventos, rodar

pytestmark = pytest.mark.lento


def projeto(pasta, cenas):
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps({
        "titulo": "Revisão", "arquivo_saida": "r.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
        "legendas": True, "cenas": cenas}, ensure_ascii=False), encoding="utf-8")
    return pasta


def relatorio(pasta):
    return json.loads((pasta / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))


CARTAO = {"tipo": "cartao", "y": 900, "linhas": [{"icone": "person", "numero": 30000, "rotulo": "HOMENS"}]}


def test_acusa_paineis_que_se_cobrem_palavra_que_nao_existe_e_regua_pequena(tmp_path, ambiente):
    pasta = projeto(tmp_path / "ruim", [
        {"id": "S01", "texto": "Trinta mil homens cavam o túnel durante onze anos inteiros.", "camera": [13.5, 42.0, 5.0],
         "elementos": [{**CARTAO, "em": ":trinta", "ate": "fim"},
                       {"tipo": "regua", "de": [13.45, 42.0], "para": [13.65, 42.0], "texto": "16 KM", "em": ":tunel"}]},
        {"id": "S02", "texto": "Mais dezenove mil homens lutam no lago numa batalha.", "camera": [13.5, 42.0, 5.0],
         "elementos": [{**CARTAO, "em": ":dezenove"}, {"tipo": "faixa", "texto": "BATALHA", "em": ":canhao", "y": 500}]},
        {"id": "S03", "texto": "O lago encolhe e vira campo de plantar.", "elementos": []},
        {"id": "S04", "texto": "Hoje crescem cenouras onde houve guerra.", "elementos": []},
    ])

    r = rodar(MOTOR_MAPA, [pasta, "--revisao", "--progresso-json"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    rel = relatorio(pasta)
    tipos = {p["tipo"] for p in rel["problemas"]}
    assert {"sobreposicao", "palavra", "regua", "fica_demais", "fechamento"} <= tipos
    assert "abertura" not in tipos  # o cartão entra na primeira palavra: o gancho está na tela
    palavra = next(p for p in rel["problemas"] if p["tipo"] == "palavra")
    assert palavra["cena"] == "S02" and "canhao" in palavra["texto"]
    sobre = next(p for p in rel["problemas"] if p["tipo"] == "sobreposicao")
    assert sobre["cena"] == "S02" and "S01" in sobre["texto"]
    folhas = sorted((pasta / "quadro-chave" / "revisao").glob("folha_*.jpg"))
    assert folhas and rel["folhas"] == [f.name for f in folhas]
    assert Image.open(folhas[0]).width >= 1000
    assert eventos(r.stdout)[-1]["fase"] == "pronto"
    assert not list((pasta / "quadro-chave").glob("*.png"))  # a revisão não mexe nos três quadros da aprovação
    assert not (pasta / "audio").exists()


def test_projeto_bem_feito_sai_sem_problemas(tmp_path, ambiente):
    pasta = projeto(tmp_path / "bom", [
        {"id": "S01", "texto": "Trinta mil homens cavam o túnel.", "camera": [13.5, 42.0, 2.4],
         "elementos": [{**CARTAO, "em": ":trinta"}]},
        {"id": "S02", "texto": "Dezenove mil lutam no lago.", "camera": [12.5, 41.9, 2.4],
         "elementos": [{"tipo": "faixa", "texto": "BATALHA", "em": ":lutam", "y": 400},
                       {"tipo": "rotulo", "texto": "ROMA", "pos": [12.48, 41.89], "desloc": [0, 80], "em": ":lago"}]},
    ])

    r = rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert relatorio(pasta)["problemas"] == []


def test_abertura_parada_e_fechamento_vazio(tmp_path, ambiente):
    """Pedido do Wedson (09/11): abertura e fechamento perfeitos. Nos 3 primeiros segundos o gancho tem de estar na tela,
    e a última cena fecha com algo dela."""
    pasta = projeto(tmp_path / "parado", [
        {"id": "S01", "texto": "Era uma vez um lago enorme no meio das montanhas da Itália.", "camera": [13.5, 42.0, 2.4],
         "elementos": [{"tipo": "titulo", "texto": "UM LAGO?", "em": ":italia"}]},
        {"id": "S02", "texto": "Hoje ali só tem plantação.", "elementos": []},
    ])

    r = rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    tipos = [p["tipo"] for p in relatorio(pasta)["problemas"]]
    assert "abertura" in tipos and "fechamento" in tipos


def test_revisao_de_novo_troca_as_folhas_velhas(tmp_path, ambiente):
    pasta = projeto(tmp_path / "duas", [
        {"id": f"S{n:02d}", "texto": "Uma frase curta qualquer para a cena.", "camera": [13.5, 42.0, 2.4], "elementos": []}
        for n in range(1, 9)])
    assert rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente).returncode == 0
    antes = len(list((pasta / "quadro-chave" / "revisao").glob("folha_*.jpg")))
    dados = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
    dados["cenas"] = dados["cenas"][:2]
    (pasta / "projeto.json").write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")

    assert rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente).returncode == 0

    depois = sorted((pasta / "quadro-chave" / "revisao").glob("folha_*.jpg"))
    assert antes > 1 and len(depois) == 1 and relatorio(pasta)["folhas"] == ["folha_01.jpg"]
