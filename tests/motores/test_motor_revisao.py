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
         "elementos": [{"tipo": "titulo", "texto": "30 MIL HOMENS", "em": ":trinta"}]},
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


def problemas(pasta, ambiente):
    r = rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    return relatorio(pasta)["problemas"]


def test_abertura_cheia_de_paineis(tmp_path, ambiente):
    """Pedido do Wedson (09/11): o vídeo chegava já com os quadrinhos na tela. A abertura é o movimento e o gancho
    (título ou faixa); cartão, barras, lupa e os outros painéis entram depois da frase do gancho."""
    cheia = projeto(tmp_path / "cheia", [
        {"id": "S01", "texto": "Trinta mil homens cavam um túnel por onze anos.", "camera": [13.5, 42.0, 2.4],
         "elementos": [{"tipo": "titulo", "texto": "11 ANOS?", "em": ":trinta"}, {**CARTAO, "em": ":homens"}]},
        {"id": "S02", "texto": "E no fim o lago some.", "elementos": [{"tipo": "faixa", "texto": "O LAGO", "em": ":lago"}]}])
    limpa = projeto(tmp_path / "limpa", [
        {"id": "S01", "texto": "Trinta mil homens cavam um túnel por onze anos.", "camera": [13.5, 42.0, 2.4],
         "elementos": [{"tipo": "titulo", "texto": "11 ANOS?", "em": ":trinta"}]},
        {"id": "S02", "texto": "E no fim o lago some.", "elementos": [{**CARTAO, "em": ":lago"}]}])

    cheios = [p for p in problemas(cheia, ambiente) if p["tipo"] == "abertura_cheia"]

    assert len(cheios) == 1 and "cartão" in cheios[0]["texto"]
    assert not [p for p in problemas(limpa, ambiente) if p["tipo"] == "abertura_cheia"]


def test_o_que_vai_dentro_da_lupa_e_conferido(tmp_path, ambiente):
    """Shorts 06 e 07 (09/11): o sol escondido embaixo da lua dentro da lupa, ícone em cima da barra de escala, e lupa
    vazia. A revisão media só a lupa por fora."""
    leste = 12 + 30 / (111.32 * 0.7431)  # 30 km a leste: fora do círculo de 40 km
    pasta = projeto(tmp_path / "lupa", [
        {"id": "S01", "texto": "No alto do céu o sol e a lua dividem o mesmo espaço por um tempo.", "camera": [12.0, 42.0, 2.4],
         "elementos": [{"tipo": "titulo", "texto": "O CÉU", "em": ":alto"}]},
        {"id": "S02", "texto": "Na lupa, o sol e a lua ficam juntos sobre a cidade enquanto o povo olha para cima.",
         "elementos": [{"tipo": "lupa", "centro": [12.0, 42.0], "km": 40, "titulo": "O CÉU", "elementos": [
             {"tipo": "icone", "icone": "sun", "pos": [12.0, 42.0]},
             {"tipo": "icone", "icone": "moon", "pos": [12.01, 42.0]},
             {"tipo": "icone", "icone": "castle", "pos": [12.0, 41.857]},
             {"tipo": "icone", "icone": "person", "pos": [leste, 42.0]}]}]},
        {"id": "S03", "texto": "E a outra lupa fica sem nada dentro dela por muito tempo, parada na tela.",
         "camera": [14.0, 41.0, 2.4], "elementos": [{"tipo": "lupa", "centro": [14.0, 41.0], "km": 40, "titulo": "NADA"}]}])

    achados = problemas(pasta, ambiente)

    dentro = [p for p in achados if p["cena"] == "S02" and "lupa" in p["texto"]]
    textos = " | ".join(p["texto"] for p in dentro)
    assert "sun" in textos and "moon" in textos and "Dentro da lupa" in textos  # um em cima do outro
    assert "escala" in textos and "castle" in textos  # em cima da barra de escala
    assert "person" in textos and "borda do círculo" in textos  # fora do círculo
    assert [p for p in achados if p["tipo"] == "lupa_vazia" and p["cena"] == "S03"]


def test_faixa_colada_no_titulo_da_lupa(tmp_path, ambiente):
    """Short 07 (09/11): a faixa em y 520 ficava 40 px acima do título da lupa: duas faixas vermelhas empilhadas."""
    colada = projeto(tmp_path / "colada", [
        {"id": "S01", "texto": "A ponte tinha mais de um quilômetro de ponta a ponta sobre o rio.", "camera": [22.6, 44.6, 2.4],
         "elementos": [{"tipo": "titulo", "texto": "1 KM", "em": ":ponte"}]},
        {"id": "S02", "texto": "O vão entre os pilares passava de trinta e oito metros.",
         "elementos": [{"tipo": "faixa", "texto": "VÃO DE 38 M", "y": 520, "tam": 64, "em": ":vao"},
                       {"tipo": "lupa", "centro": [22.6, 44.6], "km": 2, "raio": 300, "y": 950, "titulo": "A OBRA",
                        "elementos": [{"tipo": "icone", "icone": "castle", "pos": [22.6, 44.6]}]}]}])

    colados = [p for p in problemas(colada, ambiente) if p["tipo"] == "colados"]

    assert colados and "faixa" in colados[0]["texto"] and "lupa" in colados[0]["texto"]


def test_camera_parada_tempo_demais(tmp_path, ambiente):
    """Short 07 (09/11): a câmera ficou no mesmo enquadramento de 12 a 35 s, e o vídeo pareceu parado."""
    fala = "Os soldados seguem pela estrada de pedra durante dias inteiros sem parar nem para comer direito."
    parada = projeto(tmp_path / "parada", [
        {"id": f"S{n:02d}", "texto": fala, "camera": [12.5, 41.9, 2.4] if n == 1 else None, "elementos": []}
        for n in range(1, 6)])
    andando = projeto(tmp_path / "andando", [
        {"id": f"S{n:02d}", "texto": fala, "camera": [12.5 + n * 0.4, 41.9, 2.4], "elementos": []} for n in range(1, 6)])

    paradas = [p for p in problemas(parada, ambiente) if p["tipo"] == "camera_parada"]

    assert len(paradas) == 1 and paradas[0]["cena"] == "S01"
    assert not [p for p in problemas(andando, ambiente) if p["tipo"] == "camera_parada"]
