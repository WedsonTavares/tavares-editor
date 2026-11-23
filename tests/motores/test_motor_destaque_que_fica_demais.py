"""Tarefa 122j, refeita em 23/11. No vídeo 17 do Lupa no Mapa a linha amarela ficou 20 s na tela, e a primeira versão
desta medida acusava, como problema, todo destaque do mapa que atravessasse 3 cenas e 12 s. Em três projetos de verdade
(14, 17 e 20), de 12 avisos só 1 era erro: o país da história fica pintado enquanto a fala trata dele, e isso está certo.
O Wedson, no vídeo 14: "não quero que os quadros que sejam certos cheguem com erros". O tempo e as cenas não separam o
certo do errado (a linha errada do 17 e a certa do 20 têm 20 s e 5 cenas cada). Agora é uma pergunta para a IA, que lê a
fala: não é problema, não marca o quadro, e entra também o que fica o vídeo inteiro ("fica"), que a outra ignorava."""
import importlib.util
import json

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ, rodar

pytestmark = pytest.mark.lento

FALAS = ["Em mil novecentos e quarenta, a soja chegou ao Brasil pelo porto de Santos, vinda dos Estados Unidos.",
         "No começo, ela só crescia no Sul, onde o frio parecia com o das fazendas americanas de onde ela veio.",
         "Mas os cientistas brasileiros mudaram a planta, e ela passou a crescer no calor do Cerrado inteiro.",
         "Hoje, o Brasil colhe mais soja do que qualquer outro país, e vende quase tudo para a China.",
         "E a resposta para tudo isso começou num laboratório pequeno, com uma semente que ninguém queria."]


def projeto(elementos_por_cena):
    cenas = [{"id": f"S{i + 1:02d}", "texto": f, "camera": [-50.0, -18.0, 0.95], "elementos": elementos_por_cena.get(i, [])}
             for i, f in enumerate(FALAS)]
    return {"titulo": "Soja", "arquivo_saida": "s.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
            "legendas": False, "tema": "atlas2", "historia": True, "cenas": cenas}


def revisao(tmp_path, ambiente, elementos_por_cena):
    pasta = tmp_path / "soja"
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps(projeto(elementos_por_cena), ensure_ascii=False), encoding="utf-8")
    r = rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    return json.loads((pasta / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))


def test_o_destaque_que_dura_muito_e_pergunta_e_nao_problema(tmp_path, ambiente):
    rel = revisao(tmp_path, ambiente, {0: [
        {"tipo": "linha", "pontos": [[-46.3, -23.9], [-50.0, -27.0]], "em": ":Santos", "ate": "S05:resposta"},
        {"tipo": "pintar", "estado": "São Paulo", "pais": "Brasil", "cor": "#3fbf3f", "em": ":Brasil", "ate": "S05"},
        {"tipo": "pintar", "paises": ["Japão"], "cor": "#9b59d0", "em": ":soja", "fica": True}]})

    assert [p for p in rel["problemas"] if p["tipo"] == "fica_demais"] == []  # nada vai para o vermelho
    textos = " | ".join(p["texto"] for p in rel["perguntas"])
    assert len(rel["perguntas"]) == 3 and {p["cena"] for p in rel["perguntas"]} == {"S01"}, rel["perguntas"]
    assert "a linha" in textos and "São Paulo" in textos  # com o nome do lugar, para a IA saber de qual se fala
    assert "Japão" in textos and "até o fim do vídeo" in textos  # o "fica" também é perguntado
    assert len({p["texto"] for p in rel["perguntas"]}) == 3  # dois destaques da cena não saem com o mesmo texto


def test_o_que_sai_a_tempo_nao_e_perguntado(tmp_path, ambiente):
    rel = revisao(tmp_path, ambiente, {
        1: [{"tipo": "area", "pontos": [[-53.0, -25.0], [-49.0, -25.0], [-49.0, -30.0], [-53.0, -30.0]],
             "estilo": "regiao", "em": ":Sul", "ate": "S03:Cerrado"}],
        2: [{"tipo": "anel", "pos": [-47.0, -15.0], "em": ":cientistas", "ate": "S04:China"}]})

    assert rel["perguntas"] == [], rel["perguntas"]


def test_o_relatorio_diz_o_que_vale_so_no_instante(tmp_path, ambiente):
    """Para a aba pintar só o quadro em que o erro aparece, e não a cena inteira."""
    rel = revisao(tmp_path, ambiente, {
        1: [{"tipo": "rotulo", "texto": "FORA DA TELA", "pos": [-15.0, -18.0], "em": ":Sul", "ate": "S03"}]})

    assert rel["problemas"] and all(isinstance(p["instante"], bool) for p in rel["problemas"])
    de_instante = {p["tipo"] for p in rel["problemas"] if p["instante"]}
    assert "fora_da_tela" in de_instante and "abertura" not in de_instante, rel["problemas"]


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_destaque_demais", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(motor)
    return motor


def fora_da_tela(m, v, t):
    return [a for a in m.checar_instante(v, t) if a[1] == "fora_da_tela"]


def test_o_botao_de_curtir_saindo_da_tela_nao_e_erro(m, tmp_path):
    """O aviso do vídeo 14 ("o botão de curtir está fora do enquadramento") era o botão deslizando para fora, depois da
    hora dele. Na hora dele, o botão fora da tela continua acusado."""
    p = projeto({1: [{"tipo": "curtir", "em": ":começo"}]})
    v = m.Video(p, m.Linha(p, str(tmp_path), teste=True))
    botao = next(e for e in v.elems if e.s["tipo"] == "curtir")

    saindo = [botao.t1 + i * 0.05 for i in range(1, 11)]
    assert any(e is botao for t in saindo for e, _caixa in v.medir(t)[0])  # ele ainda está deslizando
    assert [a for t in saindo for a in fora_da_tela(m, v, t)] == []

    v.medir = lambda t: ([(botao, (1200.0, 860.0, 1340.0, 1240.0))], v.mapa.caixa(v.camera(t)))
    assert len(fora_da_tela(m, v, (botao.t0 + botao.t1) / 2)) == 1
