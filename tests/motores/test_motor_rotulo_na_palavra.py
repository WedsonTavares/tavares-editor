"""12/11, pedido do Wedson sobre o El Niño refeito: "teve um bugzinho de tempo quando fala 'e a costa seca'". O rótulo
"mar frio" entrou na palavra "costa", quase 0,6 s depois de a voz dizer "frio". A revisão do desenho, que volta para a IA
corrigir, agora confere: o rótulo e a etiqueta entram na palavra que nomeiam. O texto com número fica de fora ("27 anos"
é falado "vinte e sete anos"), e o que não aparece na fala da cena também."""
import json

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ, rodar

pytestmark = pytest.mark.lento

FALA = "Aqui, no Peru e no Equador, o mar fica frio e a costa seca, sem chuva nenhuma por meses."


def revisao(pasta, ambiente, elementos):
    pasta.mkdir()
    cenas = [{"id": "S01", "texto": FALA, "camera": [-80.0, -8.0, 4.0], "elementos": elementos}]
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Costa", "arquivo_saida": "c.mp4", "voz": VOZ, "fps": 30,
                                                    "palavras_por_minuto": 165, "legendas": True, "tema": "atlas",
                                                    "cenas": cenas}, ensure_ascii=False), encoding="utf-8")
    r = rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    rel = json.loads((pasta / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))
    return [p for p in rel["problemas"] if p["tipo"] == "fora_de_tempo"]


def test_o_rotulo_que_entra_longe_da_palavra_que_nomeia_volta_para_a_ia(tmp_path, ambiente):
    atrasado = revisao(tmp_path / "atrasado", ambiente,
                       [{"tipo": "rotulo", "texto": "mar frio", "pos": [-82.0, -8.0], "em": ":costa"}])
    certos = revisao(tmp_path / "certos", ambiente,
                     [{"tipo": "rotulo", "texto": "mar frio", "pos": [-82.0, -8.0], "em": ":frio"},
                      {"tipo": "rotulo", "texto": "costa seca", "pos": [-79.0, -6.0], "em": ":seca+0.25"},
                      {"tipo": "etiqueta", "texto": "6 meses", "complemento": "sem chuva", "pos": {"x": 540, "y": 500},
                       "em": ":meses"},  # com número: fica de fora
                      {"tipo": "rotulo", "texto": "Lima", "pos": [-77.0, -12.0], "em": ":peru"}])  # não está na fala

    assert len(atrasado) == 1 and "frio" in atrasado[0]["texto"], atrasado
    assert certos == [], certos
