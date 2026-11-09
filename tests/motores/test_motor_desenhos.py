"""Tarefa 34: os desenhos que o motor do mapa não tinha. No Short 03 o assunto era um lago (16 km, que o mapa base nem
tem) e um túnel, e o motor não tinha como mostrar nenhum dos dois. Agora: "area" (o lago, que encolhe), "linha" (o túnel),
"lupa" (o detalhe local com escala própria) e "corte" (a montanha vista de lado, com a água que baixa pelo túnel)."""
import json

import pytest
from PIL import Image

from tests.motores.conftest import MOTOR_MAPA, VOZ, rodar

pytestmark = pytest.mark.lento

FUCINO = [13.55, 41.98]
AGUA = (63, 111, 143)
TUNEL = (30, 22, 16)

CENAS = [
    {"id": "S01", "texto": "O lago Fucino fica nas montanhas a leste de Roma.", "camera": [13.3, 42.0, 3.0],
     "elementos": [{"tipo": "lupa", "centro": FUCINO, "km": 50, "pos": {"x": 540, "y": 900}, "raio": 330,
                    "titulo": "LAGO FUCINO", "em": ":lago", "ate": "S03:fim", "elementos": [
                        {"tipo": "area", "elipse": {"centro": FUCINO, "raios_km": [9, 6]},
                         "eventos": [{"tipo": "encolher", "em": "S03:encolhe", "para": 0.35, "dur": 1.0}]},
                        {"tipo": "linha", "pontos": [[13.44, 41.98], [13.36, 41.99]], "em": ":montanhas", "dur": 0.6,
                         "tracejada": True},
                        {"tipo": "icone", "icone": "mountains", "pos": [13.40, 42.05], "tam": 80}]}]},
    {"id": "S02", "texto": "Cláudio manda abrir um túnel pela montanha.", "elementos": []},
    {"id": "S03", "texto": "Depois o lago encolhe e vira campo.", "elementos": []},
    {"id": "S04", "texto": "De lado, a montanha fica entre o lago e o vale.", "elementos": [
        {"tipo": "corte", "titulo": "A MONTANHA NO CAMINHO", "y": 900, "ate": "S05:fim",
         "relevo": [0.3, 0.32, 0.35, 0.6, 0.9, 0.85, 0.55, 0.25, 0.18],
         "agua": [{"de": 0.0, "ate": 0.36, "nivel": 0.5, "baixar": {"em": "S05:baixa", "para": 0.36, "dur": 0.8}}],
         "tunel": {"de": [0.3, 0.37], "para": [0.86, 0.2], "em": ":montanha", "dur": 0.6, "fluxo": {"em": "S05:baixa"}},
         "rotulos": [{"x": 0.16, "y": 0.75, "texto": "LAGO"}, {"x": 0.9, "y": 0.45, "texto": "VALE"}]}]},
    {"id": "S05", "texto": "A água baixa pelo túnel e corre para o vale.", "elementos": []},
]


def tempos(cenas):
    """Início e fim de cada cena sem narração (o tempo que o motor estima pela fala)."""
    t, out = 0.25, {}
    for c in cenas:
        d = max(1.2, len(c["texto"].split()) / (165 / 60))
        out[c["id"]] = (t, t + d)
        t += d + 0.12
    return out


def contar(im, cor, caixa, tolerancia=28):
    recorte = im.crop(caixa).convert("RGB")
    return sum(1 for p in recorte.getdata() if sum((a - b) ** 2 for a, b in zip(p, cor)) <= tolerancia ** 2)


@pytest.fixture
def fucino(tmp_path):
    pasta = tmp_path / "fucino"
    pasta.mkdir()
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Fucino", "arquivo_saida": "f.mp4", "voz": VOZ, "fps": 30,
                                                    "legendas": True, "cenas": CENAS}, ensure_ascii=False), encoding="utf-8")
    return pasta


def quadros(pasta, ambiente, *instantes):
    r = rodar(MOTOR_MAPA, [pasta, "--quadros", ",".join(f"{t:.2f}" for t in instantes)], ambiente)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    arquivos = sorted((pasta / "quadro-chave").glob("*.png"))
    return [Image.open(a) for a in arquivos]


def test_a_lupa_mostra_o_lago_e_o_tunel_e_o_lago_encolhe(fucino, ambiente):
    t = tempos(CENAS)
    cheio, seco = quadros(fucino, ambiente, t["S02"][1] - 0.2, t["S03"][1] - 0.05)
    disco = (540 - 280, 900 - 280, 540 + 280, 900 + 280)

    agua_cheio, agua_seco = contar(cheio, AGUA, disco), contar(seco, AGUA, disco)

    assert agua_cheio > 15000  # o lago de 18 km por 12 aparece grande dentro da lupa
    assert agua_seco < agua_cheio * 0.45  # e encolhe
    assert contar(cheio, (46, 34, 25), disco, 20) > 400  # o túnel tracejado e o contorno do lago


def test_o_corte_mostra_o_tunel_e_a_agua_que_baixa(fucino, ambiente):
    t = tempos(CENAS)
    antes, depois = quadros(fucino, ambiente, t["S04"][0] + 0.4, t["S05"][1] - 0.05)
    painel = (60, 900 - 280, 1020, 900 + 280)

    assert contar(depois, AGUA, painel) < contar(antes, AGUA, painel) * 0.8  # o nível baixou
    assert contar(depois, TUNEL, painel, 18) > contar(antes, TUNEL, painel, 18) + 1500  # o túnel apareceu


def test_icone_trazido_da_internet_fica_na_pasta_do_video(tmp_path, ambiente):
    """Pedido do Wedson (09/11): se faltar um recurso, a IA pode pegar na internet. O painel baixa o ícone do
    game-icons.net ("autor/nome") para icones/ da pasta do vídeo, e o motor acha lá."""
    from PIL import ImageDraw
    pasta = tmp_path / "icone"
    (pasta / "icones").mkdir(parents=True)
    mascara = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(mascara).rectangle((40, 40, 260, 260), fill=255)
    mascara.save(pasta / "icones" / "delapouite--dig-hole.png")
    (pasta / "projeto.json").write_text(json.dumps({"titulo": "Ícone", "arquivo_saida": "i.mp4", "voz": VOZ, "cenas": [
        {"id": "S01", "texto": "Eles cavam um buraco enorme.", "camera": [13.3, 42.0, 3.0],
         "elementos": [{"tipo": "icone", "icone": "delapouite/dig-hole", "pos": {"x": 540, "y": 900}, "tam": 300,
                        "cor": "#a8261f", "em": "S01"}]}]}, ensure_ascii=False), encoding="utf-8")

    (quadro,) = quadros(pasta, ambiente, 1.5)

    assert contar(quadro, (168, 38, 31), (400, 760, 680, 1040), 30) > 20000  # o quadrado vermelho do ícone baixado


def test_lupa_e_corte_entram_na_revisao_como_paineis(fucino, ambiente):
    r = rodar(MOTOR_MAPA, [fucino, "--revisao"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    rel = json.loads((fucino / "quadro-chave" / "revisao" / "relatorio.json").read_text(encoding="utf-8"))
    assert not [p for p in rel["problemas"] if p["tipo"] in ("sobreposicao", "legenda", "fora_da_tela")], rel["problemas"]
