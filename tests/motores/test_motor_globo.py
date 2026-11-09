"""Tarefa 38: o globo. Pedido do Wedson (09/11): abrir num mapa-múndi redondo que gira e dá zoom onde é Roma, e no meio do
vídeo girar para achar o lugar, "com cuidado e sem exageros, apenas para dar uma imersão maior". Depois do mergulho, o
vídeo segue igual ao mapa plano."""
import json
import shutil

import pytest
from PIL import Image, ImageChops, ImageStat

from tests.motores.conftest import MOTOR_MAPA, VOZ, rodar

pytestmark = pytest.mark.lento

ROMA, ALEXANDRIA = [12.5, 41.9, 2.4], [29.9, 31.2, 2.4]
CENAS = [
    {"id": "S01", "texto": "Em sessenta e sete antes de Cristo Roma era a maior cidade do mundo e passava fome.",
     "camera": ROMA, "globo": {"de": [-40, 10]},
     "elementos": [{"tipo": "titulo", "texto": "ROMA", "em": ":roma", "y": 300},
                   {"tipo": "icone", "icone": "greek-temple", "pos": [12.48, 41.89], "em": ":cidade"}]},
    {"id": "S02", "texto": "O trigo vinha de Alexandria, do outro lado do mar, em navios cheios de grãos.",
     "camera": ALEXANDRIA, "globo": {}, "elementos": []},
    {"id": "S03", "texto": "E os piratas atacavam esses navios no caminho.", "elementos": []},
]


def tempos(cenas):
    t, out = 0.25, {}
    for c in cenas:
        d = max(1.2, len(c["texto"].split()) / (165 / 60))
        out[c["id"]] = (t, t + d)
        t += d + 0.12
    return out


def montar(pasta, cenas):
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Globo", "arquivo_saida": "g.mp4", "voz": VOZ, "fps": 30,
                                                    "legendas": True, "cenas": cenas}, ensure_ascii=False), encoding="utf-8")
    return pasta


@pytest.fixture
def com_e_sem(tmp_path):
    sem = [{k: v for k, v in c.items() if k != "globo"} for c in CENAS]
    return montar(tmp_path / "com", CENAS), montar(tmp_path / "sem", sem)


def quadros(pasta, ambiente, *instantes):
    shutil.rmtree(pasta / "quadro-chave", ignore_errors=True)
    r = rodar(MOTOR_MAPA, [pasta, "--quadros", ",".join(f"{t:.2f}" for t in instantes)], ambiente)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    return [Image.open(a).convert("RGB") for a in sorted((pasta / "quadro-chave").glob("*.png"))]


def brilho(im, caixa):
    return sum(ImageStat.Stat(im.crop(caixa).convert("L")).mean)


def diferenca(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b).convert("L")).mean)


def test_a_abertura_comeca_no_globo_e_mergulha_no_mapa_sem_pulo(com_e_sem, ambiente):
    com, sem = com_e_sem
    t = tempos(CENAS)
    depois = t["S01"][0] + 3.2 + 0.3

    globo, mapa = quadros(com, ambiente, 0.8, depois)
    (plano,) = quadros(sem, ambiente, depois)

    assert brilho(globo, (0, 0, 160, 160)) < 30  # o espaço escuro em volta da Terra
    assert brilho(globo, (440, 780, 640, 980)) > 70  # a Terra no meio da tela
    assert diferenca(mapa, plano) < 1.5  # depois do mergulho, o vídeo é o mesmo do mapa plano


def test_no_meio_do_video_o_globo_faz_a_viagem_e_volta_ao_mapa(com_e_sem, ambiente):
    com, sem = com_e_sem
    t = tempos(CENAS)
    meio, depois = t["S02"][0] + 3.2 * 0.45, t["S02"][0] + 3.2 + 0.3

    fim = t["S02"][0] + 3.2
    viagem, antes_do_fim, depois_do_fim, chegada = quadros(com, ambiente, meio, fim - 0.01, fim + 0.01, depois)
    viagem_plana, chegada_plana = quadros(sem, ambiente, meio, depois)

    assert diferenca(viagem, viagem_plana) > 8  # a viagem é pelo globo, não pelo mapa plano
    assert diferenca(antes_do_fim, depois_do_fim) < 1.5  # o mergulho termina sem pulo
    assert diferenca(chegada, chegada_plana) < 3  # e chega ao mesmo lugar do mapa plano (o empurrão da cena varia um pouco)


def test_o_mundo_do_globo_bate_com_o_mapa_base():
    """Pergunta do Wedson (09/11): "o mapa tá correto, foi conferido?". Terra e mar do globo (Natural Earth) conferidos
    contra o mapa base, que veio de outra fonte, em milhares de pontos da região do mapa. A costa (o traço) não conta."""
    import random
    from tests.motores.conftest import RAIZ
    assets = RAIZ / "motores" / "mapa" / "assets"
    m = json.loads((assets / "mapa_meta.json").read_text(encoding="utf-8"))
    base = Image.open(assets / "mapa_base.jpg").convert("RGB")
    mundo = Image.open(assets / "mundo.jpg").convert("RGB")

    def terra(c):
        return c[0] > 150 and c[0] - c[2] > 15

    def costa(c):
        return c[0] < 110 and c[2] < 70

    rnd, iguais, total = random.Random(1), 0, 0
    for _ in range(3000):
        lon, lat = rnd.uniform(-12, 44), rnd.uniform(28, 62)
        a = base.getpixel((int((lon - m["lon0"]) * m["cx"] * m["k"]), int((m["lat1"] - lat) * m["k"])))
        b = mundo.getpixel((int((lon + 180) / 360 * mundo.width), int((90 - lat) / 180 * mundo.height)))
        if costa(a) or costa(b):
            continue
        total += 1
        iguais += terra(a) == terra(b)

    assert iguais / total > 0.97, f"terra e mar iguais em só {iguais}/{total} pontos"


def test_a_revisao_nao_acusa_o_que_e_do_mapa_enquanto_o_globo_esta_na_tela(com_e_sem, ambiente):
    com, _ = com_e_sem

    r = rodar(MOTOR_MAPA, [com, "--revisao"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    rel = json.loads((com / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))
    assert not [p for p in rel["problemas"] if p["tipo"] == "fora_da_tela"], rel["problemas"]
