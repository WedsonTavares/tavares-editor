"""Tarefa 122j (21/11, pedido do Wedson: "pode deixar o claude mais eficiente na precisão"): no vídeo 17 do Lupa no Mapa a
linha amarela ficou 20 s na tela e o verde do Cerrado atravessou a resposta e o fecho, e a revisão do desenho não viu: ela
só vigiava os painéis. No Atlas 2.0, ela passa a acusar a linha, a área, o anel e o país pintado que atravessam 3 cenas ou
mais e ficam 12 s ou mais na tela. O "fica" (a cor de cada lado, na história com lados) fica de fora, e o anel que dura a
frase cortada em cenas curtas também. Só acrescenta o aviso para a IA: o desenho do vídeo não muda."""
import json

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ, rodar

pytestmark = pytest.mark.lento

FALAS = ["Em mil novecentos e quarenta, a soja chegou ao Brasil pelo porto de Santos, vinda dos Estados Unidos.",
         "No começo, ela só crescia no Sul, onde o frio parecia com o das fazendas americanas de onde ela veio.",
         "Mas os cientistas brasileiros mudaram a planta, e ela passou a crescer no calor do Cerrado inteiro.",
         "Hoje, o Brasil colhe mais soja do que qualquer outro país, e vende quase tudo para a China.",
         "E a resposta para tudo isso começou num laboratório pequeno, com uma semente que ninguém queria."]


def revisao(tmp_path, ambiente, elementos_por_cena):
    pasta = tmp_path / "soja"
    pasta.mkdir()
    cenas = [{"id": f"S{i + 1:02d}", "texto": f, "camera": [-50.0, -18.0, 0.95], "elementos": elementos_por_cena.get(i, [])}
             for i, f in enumerate(FALAS)]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Soja", "arquivo_saida": "s.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": False, "tema": "atlas2",
                                                    "historia": True, "cenas": cenas}, ensure_ascii=False), encoding="utf-8")
    r = rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    rel = json.loads((pasta / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))
    return [p for p in rel["problemas"] if p["tipo"] == "fica_demais"]


def test_a_linha_que_atravessa_o_video_volta_para_a_ia(tmp_path, ambiente):
    demais = revisao(tmp_path, ambiente, {0: [
        {"tipo": "linha", "pontos": [[-46.3, -23.9], [-50.0, -27.0]], "em": ":Santos", "ate": "S05:resposta"}]})

    assert len(demais) == 1 and demais[0]["cena"] == "S01", demais
    assert "linha" in demais[0]["texto"].lower() and '"ate"' in demais[0]["texto"]


def test_o_que_sai_a_tempo_e_o_lado_da_historia_ficam(tmp_path, ambiente):
    demais = revisao(tmp_path, ambiente, {
        0: [{"tipo": "pintar", "paises": ["Brasil"], "cor": "#3fbf3f", "em": ":Brasil", "fica": True}],  # o lado: fica
        1: [{"tipo": "area", "pontos": [[-53.0, -25.0], [-49.0, -25.0], [-49.0, -30.0], [-53.0, -30.0]],
             "estilo": "regiao", "em": ":Sul", "ate": "S03:Cerrado"}],  # sai na cena seguinte
        2: [{"tipo": "anel", "pos": [-47.0, -15.0], "em": ":cientistas", "ate": "S04:China"}]})  # 2 cenas

    assert demais == [], demais
