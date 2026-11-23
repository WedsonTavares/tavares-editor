"""Tarefa 122 (21/11), o vídeo 20 do Lupa no Mapa (a Pangeia): "o globo não tá afastando, tá ficando muito colado [...]
uma hora dá certo, outra hora não dá". No plano de câmera do motor:
- S04 → S05 (Brasil → África, 48°): o lugar não dava os 2 s do globo, e o voo plano herdava o "afasta 0" do globo;
- S10, S15 e S19 (26° a 40°): a trava da tarefa 88 contava o painel do ano, que fica na tela, e a viagem caía no mínimo de
  0,7 s, qualquer que fosse a distância.
Agora, no Atlas 2.0: sem o globo, o voo afasta pela distância; só o que é preso ao mapa segura a câmera; a viagem longa
tem um mínimo pela distância (o globo, 2 s); e a revisão acusa a viagem que ainda anda quando a informação do mapa entra.
Fora do Atlas 2.0 nada muda (a rede de segurança dos quadros de controle confere)."""
import importlib.util
import json
import math

import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ, rodar

pytestmark = pytest.mark.lento

BRASIL, AFRICA = [-47.0, -27.0, 1.1], [6.0, -24.0, 0.95]


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_transicoes_atlas2", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def projeto(cenas, tema="atlas2"):
    for c in cenas:
        c.setdefault("elementos", [])
    return {"titulo": "Pangeia", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
            "legendas": False, "tema": tema, "cenas": cenas, "historia": tema == "atlas2"}


def video(m, tmp_path, cenas, nome, tema="atlas2"):
    p = projeto(cenas, tema)
    pasta = tmp_path / nome
    pasta.mkdir()
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def distancia(a, b):
    return math.hypot((b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), b[1] - a[1])


def fim_da_viagem(v, i):
    return v.partida.get(i, v.L.inicio[v.L.ordem[i]]) + v.viagens[i]["dur"]


# o oceano entre os dois, numa frase curta, e a câmera já sai dali na frase seguinte (o lugar não dá os 2 s do globo)
OCEANO = [
    {"id": "S01", "texto": "O mesossauro, um réptil de água rasa, vivia no Brasil e na África.", "camera": BRASIL},
    {"id": "S02", "texto": "Ele não cruzaria o mar.", "camera": AFRICA},
    {"id": "S03", "texto": "Como ele chegou aos dois lados do oceano?", "camera": [3.0, -12.0, 0.95]},
]


def test_sem_tempo_para_o_globo_o_voo_plano_afasta_pela_distancia(m, tmp_path):
    v = video(m, tmp_path, [dict(c) for c in OCEANO], "oceano")

    assert distancia(BRASIL, AFRICA) > m.LONGE_DO_GLOBO and "S02" not in v.globos  # longe, mas o lugar é curto
    viagem = v.viagens[1]
    assert viagem["afasta"] >= 1.0  # antes: 0, herdado do plano do globo (o Atlântico atravessado colado no mapa)
    meio = v.partida.get(1, v.L.inicio["S02"]) + viagem["dur"] / 2
    assert v.camera(meio)[2] < 0.8 * min(BRASIL[2], AFRICA[2])  # no meio da viagem, a câmera está afastada


def test_a_camera_no_zoom_minimo_tambem_afasta_ate_no_maximo_a_terra_inteira(m, tmp_path):
    """A causa mais funda (tarefa 93 pôs o mínimo de 0,95 em toda a câmera do Atlas 2.0): o voo calculava o afastamento e
    o mínimo cortava, e o Claude põe quase toda câmera do modo história em 0,95. No Atlas 2.0 o mapa é o globo e abaixo
    de 0,95 não há borda: no meio do voo a câmera afasta, até no máximo a Terra inteira na tela; nas pontas, nada muda."""
    cenas = [{"id": "S01", "texto": "O Nordeste do Brasil tem a ponta mais perto da África.", "camera": [-38.0, -6.0, 0.95]},
             {"id": "S02", "texto": "Do outro lado, o Golfo da Guiné tem o recorte que encaixa nela.", "camera": [4.0, 2.0, 0.95]},
             {"id": "S03", "texto": "Lá embaixo, a Antártida inteira fica longe dos dois, no fundo do mapa.",
              "camera": [0.0, -75.0, 0.95]}]
    v = video(m, tmp_path, cenas, "zoom_minimo")

    for i in (1, 2):
        sai = v.partida.get(i, v.L.inicio[v.L.ordem[i]])
        zooms = [v.camera(sai + v.viagens[i]["dur"] * k / 20)[2] for k in range(21)] if i in v.viagens else []
        if not zooms:
            continue
        assert min(zooms) < 0.7  # afastou de verdade (antes: preso em 0,95, colado no mapa)
        assert min(zooms) >= v.zoom_da_terra - 1e-6  # e nunca mais longe que a Terra inteira
        assert zooms[0] == pytest.approx(0.95, abs=0.02) and zooms[-1] == pytest.approx(0.95, abs=0.02)  # sem pulo


def test_o_voo_afasta_so_o_bastante_para_a_origem_e_o_destino_caberem(m, tmp_path):
    """21/11, o vídeo 20 refeito: os voos de 22° a 34° iam até a Terra inteira, parada no espaço (o Wedson: "o efeito de
    transição tá demais, reduza ele pra 50%"; "se a viagem for longa pode ir mais zoom"). Agora o voo afasta o bastante
    para os dois lugares caberem juntos na tela, com folga: o curto afasta pouco, o longo mais, e a Terra inteira fica
    para o globo."""
    cenas = [{"id": "S01", "texto": "Há uns duzentos milhões de anos, a Pangeia inteira começou a se partir pelo meio.",
              "camera": [-4.0, 6.0, 0.95]},
             {"id": "S02", "texto": "Há uns cento e trinta milhões de anos, o rasgo chegou ao sul, entre Brasil e África.",
              "camera": [8.0, -14.0, 0.95]},
             {"id": "S03", "texto": "Mais tarde, o mar avançou para o sul e abriu o caminho até a ponta da América.",
              "camera": [-30.0, -40.0, 0.95]}]
    v = video(m, tmp_path, cenas, "na_medida")

    curto, longo = v.viagens[1], v.viagens[2]
    assert curto["afasta"] < longo["afasta"]  # a viagem mais longa afasta mais
    for i in (1, 2):
        sai = v.partida.get(i, v.L.inicio[v.L.ordem[i]])
        meio = sai + v.viagens[i]["dur"] / 2
        cam = v.camera(meio)
        assert cam[2] < 0.8 * 0.95  # afastou
        assert cam[2] > 1.4 * v.zoom_da_terra  # e não foi até a Terra inteira
        caixa = v.mapa.caixa(cam)
        for lon, lat, _z in (cenas[i - 1]["camera"], cenas[i]["camera"]):  # no meio do voo, os dois lugares na tela
            x, y = v.mapa.para_tela(caixa, lon, lat)
            assert 0 <= x <= m.W and 0 <= y <= m.H, (i, lon, lat, x, y)


def test_o_retrato_espera_a_camera_chegar(m, tmp_path):
    """21/11, o vídeo 20 refeito: o retrato do Wegener aparecia transparente por cima do globo ainda girando. O retrato, a
    foto e o documento esperam a câmera; só o ano, o título, a faixa, o carimbo e o contador entram com ela andando."""
    cenas = [{"id": "S01", "texto": "Os continentes se encaixam como peças de um quebra-cabeça.", "camera": [2.0, -6.0, 0.95],
              "elementos": [{"tipo": "carimbo", "texto": "A ÚLTIMA PEÇA", "em": ":peças"}]},
             {"id": "S02", "texto": "Alfred Wegener usou esse encaixe para dizer que os continentes andam.",
              "camera": [-30.0, -6.0, 1.0],
              "elementos": [{"tipo": "ano", "ano": "1912", "nome": "A ideia", "em": ":Alfred"},
                            {"tipo": "documento", "cabecalho": "Petermanns Geographische Mitteilungen",
                             "titulo": "Die Entstehung der Kontinente", "data": "1912", "pos": {"x": 760, "y": 900},
                             "em": ":dizer"}]}]  # como o retrato do vídeo 20, umas palavras depois do começo
    v = video(m, tmp_path, cenas, "retrato")

    retrato = next(e for e in v.elems if e.s["tipo"] == "documento")  # o cartão preso na tela, como o retrato
    assert fim_da_viagem(v, 1) <= retrato.t0 + 1e-6 or (
        "S02" in v.globos and v.globos["S02"]["t0"] + v.globos["S02"]["dur"] <= retrato.t0 + 1e-6)
    assert v.preso_na_tela(next(e for e in v.elems if e.s["tipo"] == "ano"))
    assert not v.preso_na_tela(retrato)


def test_no_modo_historia_a_camera_so_sai_quando_a_voz_termina_a_frase(m, tmp_path):
    """22/11, o vídeo 20 remontado (o Wedson: "a partir do 0:50 fica tudo mal colocado, frases cortadas"): o globo para a
    S15 saía 1 s antes de a voz terminar "a última peça a sair", com o som da viagem por cima do fim da frase. No modo
    história (o Lupa no Mapa), a câmera espera a frase da cena anterior terminar."""
    cenas = [{"id": "S01", "texto": "Ela se soltou, a última peça a sair do encaixe.", "camera": [2.0, -6.0, 0.95],
              "elementos": [{"tipo": "anel", "pos": [4.6, 4.4], "em": ":soltou"}]},
             {"id": "S02", "texto": "Alfred Wegener usou esse encaixe para dizer que os continentes andam.",
              "camera": [-30.0, -6.0, 1.0], "globo": {},
              "elementos": [{"tipo": "contorno", "pais": "Brasil", "em": ":Wegener", "dur": 1.0}]}]
    v = video(m, tmp_path, cenas, "fim_da_frase")

    fim_da_fala = v.L.palavras["S01"][-1][2]
    g = v.globos["S02"]
    assert g["t0"] >= fim_da_fala - 1e-6  # a câmera sai depois de a voz terminar
    assert g["dur"] >= m.GLOBO_MINIMO_S - 1e-6


def test_o_painel_do_ano_na_primeira_palavra_nao_espreme_a_viagem(m, tmp_path):
    """A data entra na primeira palavra ("Há uns 130 milhões"): ela fica no alto da tela e pode entrar com a câmera andando.
    O que segura a câmera é a linha, presa ao mapa. O impacto no fim da cena anterior também não prende a câmera."""
    cenas = [{"id": "S01", "texto": "Há uns 200 milhões de anos, a Pangeia começou a se partir.", "camera": [-4.0, 6.0, 0.95],
              "elementos": [{"tipo": "linha", "pontos": [[-17.8, 13.0], [-16.6, 24.3]], "em": ":200", "dur": 1.0},
                            {"tipo": "impacto", "em": ":partir", "som": False}]},
             {"id": "S02", "texto": "Há uns 130 milhões de anos, o rasgo chegou ao sul da África.", "camera": [8.0, -20.0, 1.15],
              "elementos": [{"tipo": "ano", "ano": "130 milhões", "nome": "de anos atrás", "em": ":130"},
                            {"tipo": "linha", "pontos": [[16.6, -32.5], [12.4, -12.0]], "em": ":anos", "dur": 1.5}]}]
    v = video(m, tmp_path, cenas, "ano")

    linha = next(e for e in v.elems if e.cena == "S02" and e.s["tipo"] == "linha")
    assert v.viagens[1]["dur"] >= m.minimo_da_viagem(distancia(cenas[0]["camera"], cenas[1]["camera"])) - 1e-6
    assert fim_da_viagem(v, 1) <= linha.t0 + 1e-6  # chegou antes da linha: ela se desenha com a câmera parada
    assert v.partida[1] < v.L.inicio["S02"]  # saiu antes da cena, sem esperar o impacto do fim da anterior


def test_a_viagem_longa_nunca_vira_um_pulo(m, tmp_path):
    """Mesmo com a informação do mapa na primeira palavra das duas cenas, a viagem de 30° não cai abaixo do mínimo da
    distância (antes: 0,7 s, colada no mapa)."""
    cenas = [{"id": "S01", "texto": "O Wegener viu o encaixe do Brasil.", "camera": [-24.0, -4.0, 1.0],
              "elementos": [{"tipo": "contorno", "pais": "Brasil", "em": ":Brasil", "dur": 1.0}]},
             {"id": "S02", "texto": "Brasil e África se encaixam na fenda do sul.", "camera": [8.0, -20.0, 1.15],
              "elementos": [{"tipo": "anel", "pos": [12.0, -18.0], "em": ":Brasil"}]}]
    v = video(m, tmp_path, cenas, "pulo")

    dist = distancia(cenas[0]["camera"], cenas[1]["camera"])
    assert 25 < dist < m.LONGE_DO_GLOBO
    assert v.viagens[1]["dur"] >= m.minimo_da_viagem(dist) - 1e-6
    assert m.minimo_da_viagem(dist) >= 1.4 and m.minimo_da_viagem(3.0) == pytest.approx(m.VIAGEM_MINIMA_S)
    sai = v.partida.get(1, v.L.inicio["S02"])
    zooms = [v.camera(sai + v.viagens[1]["dur"] * k / 20)[2] for k in range(21)]
    assert min(zooms) < 0.85 * min(cenas[0]["camera"][2], cenas[1]["camera"][2])  # afasta, sem virar um pulo colado


def test_o_globo_espremido_tem_pelo_menos_2_segundos(m, tmp_path):
    cenas = [{"id": "S01", "texto": "Os geólogos recusaram a ideia de Wegener.", "camera": [-50.0, -12.0, 0.95],
              "elementos": [{"tipo": "seta", "de": [-37.5, -11.0], "para": [-55.0, -12.5], "em": ":Wegener"}]},
             {"id": "S02", "texto": "Groenlândia, mil novecentos e trinta: ele morreu lá, sem a resposta.",
              "camera": [-42.0, 72.0, 1.15],
              "elementos": [{"tipo": "contorno", "pais": "Groenlândia", "em": ":Groenlândia", "dur": 1.0}]}]
    v = video(m, tmp_path, cenas, "groenlandia")

    assert "S02" in v.globos and v.globos["S02"]["dur"] >= 2.0 - 1e-6  # antes: 1,5 s


def test_fora_do_atlas_2_a_viagem_continua_como_era(m, tmp_path):
    v = video(m, tmp_path, [dict(c) for c in OCEANO], "atlas", tema="atlas")

    assert v.partida == {}  # sem a trava da tarefa 88
    assert v.viagens[1]["afasta"] == 0.0  # o Atlas antigo segue como estava (o globo sem tempo vira voo sem afastar)


def revisao(m, tmp_path, ambiente, cenas, nome):
    pasta = tmp_path / nome
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps(projeto(cenas), ensure_ascii=False), encoding="utf-8")
    r = rodar(MOTOR_MAPA, [pasta, "--revisao"], ambiente)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    return pasta / "quadro-chave" / "revisao", json.loads(
        (pasta / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))


def test_a_revisao_acusa_a_viagem_longa_que_anda_quando_o_mapa_entra(m, tmp_path, ambiente):
    cenas = [{"id": "S01", "texto": "O Wegener viu o encaixe do Brasil.", "camera": [-24.0, -4.0, 1.0],
              "elementos": [{"tipo": "contorno", "pais": "Brasil", "em": ":Brasil", "dur": 1.0}]},
             {"id": "S02", "texto": "Fenda do sul, onde a África se soltou.", "camera": [8.0, -20.0, 1.15],
              "elementos": [{"tipo": "anel", "pos": [12.0, -18.0], "em": ":Fenda"}]}]
    _pasta, rel = revisao(m, tmp_path, ambiente, cenas, "andando")

    andando = [p for p in rel["problemas"] if p["tipo"] == "viagem_andando"]
    assert len(andando) == 1 and andando[0]["cena"] == "S02", rel["problemas"]
    assert "palavra" in andando[0]["texto"]
    # 23/11: vale só até a câmera chegar (depois, o quadro da cena está certo e não é marcado)
    assert andando[0]["instante"] is True and andando[0]["ate"] > andando[0]["de"]


def test_a_revisao_guarda_cada_quadro_com_a_cena_o_segundo_e_a_marca(m, tmp_path, ambiente):
    """Para a aba Quadro-chave mostrar todos os quadros (pedido do Wedson em 21/11: "eu quero que apareça todos os quadros
    [...] e os que tiver estranho [...] ele marca qual que é"): além das folhas, cada quadro solto, na ordem do vídeo."""
    pasta, rel = revisao(m, tmp_path, ambiente, [dict(c) for c in OCEANO], "quadros")

    quadros = rel["quadros"]
    assert len(quadros) >= len(OCEANO) and [q["t"] for q in quadros] == sorted(q["t"] for q in quadros)
    assert {q["cena"] for q in quadros} == {"S01", "S02", "S03"}
    for q in quadros:
        assert (pasta / q["arquivo"]).is_file() and "/" in q["arquivo"]  # em revisao/quadros/
        assert isinstance(q["marcado"], bool)
    assert rel["folhas"]  # as folhas continuam (a IA lê por elas)
