"""Tarefa 48: o cenário com mais variedade, sem perder o mapa como centro. Pedido do Wedson em 10/11: "está um cenário
muito repetitivo, de só um mapinha ali; a gente pode juntar umas cores, melhorar as animações; pode procurar fotos ou
animações na internet, sem perder o centro do vídeo".

- "luz" na cena: as cores do mapa mudam com o clima da história (noite, fogo, ouro, frio, antigo, tempestade, guerra),
  com troca suave na virada da cena; a cena sem "luz" continua a da anterior.
- "ambiente" na cena: partículas por cima do mapa (brasas, neve, chuva, poeira, fumaça), só naquela cena.
- "foto": uma foto ou pintura do Wikimedia Commons num quadro (moldura de papel, fita, legenda), com o tratamento do mapa
  e um zoom lento por dentro. É um painel, como o medalhão.
- "impacto": o mapa treme e a tela pisca na palavra (uma explosão, a muralha que cai).
Sem nada disso, o quadro sai igual ao de antes."""
import importlib.util
import json

import pytest
from PIL import Image, ImageChops, ImageStat

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento

TEXTO_1 = "Roma tinha um problema enorme com os piratas no mar."
TEXTO_2 = "Em três meses o mar ficou limpo de novo."


@pytest.fixture(scope="module")
def motor():
    spec = importlib.util.spec_from_file_location("motor_mapa_cenario", MOTOR_MAPA)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def video(motor, pasta, s01=None, s02=None, elementos=None, **projeto):
    proj = {"titulo": "Cenário", "arquivo_saida": "c.mp4", "voz": VOZ, "legendas": False, **projeto,
            "cenas": [{"id": "S01", "texto": TEXTO_1, "camera": [16.0, 37.8, 1.6], "elementos": elementos or [], **(s01 or {})},
                      {"id": "S02", "texto": TEXTO_2, "camera": [16.0, 37.8, 1.6], **(s02 or {})}]}
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "projeto.json").write_text(json.dumps(proj, ensure_ascii=False), encoding="utf-8")
    return motor.Video(proj, motor.Linha(proj, str(pasta), teste=True))


def meio(v, cena):
    return (v.L.inicio[cena] + v.L.fim_cena(cena)) / 2


def media(im, caixa=None):
    return ImageStat.Stat((im.crop(caixa) if caixa else im).convert("RGB")).mean  # [r, g, b]


def diferente(a, b, caixa=None, limiar=12):
    d = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    if caixa:
        d = d.crop(caixa)
    return d.convert("L").point(lambda v: 255 if v > limiar else 0).getbbox() is not None


# ------------------------------------------------------------------ luz
def test_sem_luz_o_quadro_fica_como_antes(motor, tmp_path):
    antes = video(motor, tmp_path / "a")
    dia = video(motor, tmp_path / "b", s01={"luz": "dia"})
    t = meio(antes, "S01")

    assert not diferente(antes.quadro(t), dia.quadro(t), limiar=1)


def test_a_luz_da_noite_escurece_e_azula_o_mapa(motor, tmp_path):
    antes = video(motor, tmp_path / "a")
    noite = video(motor, tmp_path / "b", s01={"luz": "noite"})
    t = meio(antes, "S01")
    r0, g0, b0 = media(antes.quadro(t))
    r1, g1, b1 = media(noite.quadro(t))

    assert (r1 + g1 + b1) < 0.75 * (r0 + g0 + b0)  # mais escuro
    assert b1 / max(r1, 1) > b0 / max(r0, 1) * 1.15  # mais azul


def test_a_luz_do_fogo_esquenta(motor, tmp_path):
    antes = video(motor, tmp_path / "a")
    fogo = video(motor, tmp_path / "b", s01={"luz": "fogo"})
    t = meio(antes, "S01")
    r0, _g0, b0 = media(antes.quadro(t))
    r1, _g1, b1 = media(fogo.quadro(t))

    assert r1 / max(b1, 1) > r0 / max(b0, 1) * 1.2


def test_a_luz_continua_na_cena_seguinte_e_troca_suave(motor, tmp_path):
    so_s01 = video(motor, tmp_path / "a", s01={"luz": "noite"})
    volta = video(motor, tmp_path / "b", s01={"luz": "noite"}, s02={"luz": "dia"})
    antes = video(motor, tmp_path / "c")
    t2 = meio(antes, "S02")

    assert diferente(so_s01.quadro(t2), antes.quadro(t2))  # S02 sem luz continua a noite da S01
    assert not diferente(volta.quadro(t2), antes.quadro(t2), limiar=1)  # "dia" volta ao normal
    virada = volta.L.inicio["S02"]
    escuro, claro = sum(media(volta.quadro(virada - 0.05))), sum(media(volta.quadro(virada + 1.2)))
    no_meio = sum(media(volta.quadro(virada + 0.45)))
    assert escuro < no_meio < claro  # a troca é suave, sem pulo


def test_luz_do_projeto_vale_para_todas_as_cenas(motor, tmp_path):
    antes = video(motor, tmp_path / "a")
    antigo = video(motor, tmp_path / "b", luz="antigo")

    assert diferente(antes.quadro(meio(antes, "S02")), antigo.quadro(meio(antes, "S02")))


# ------------------------------------------------------------------ ambiente
def test_o_ambiente_poe_particulas_que_se_mexem(motor, tmp_path):
    antes = video(motor, tmp_path / "a")
    brasas = video(motor, tmp_path / "b", s01={"ambiente": "brasas"})
    t = meio(antes, "S01")

    assert diferente(antes.quadro(t), brasas.quadro(t))
    assert diferente(brasas.quadro(t), brasas.quadro(t + 0.2))  # sobem
    t2 = meio(antes, "S02") + 0.5
    assert not diferente(antes.quadro(t2), brasas.quadro(t2), limiar=1)  # só na cena dela


@pytest.mark.parametrize("nome", ["neve", "chuva", "poeira", "fumaca"])
def test_cada_ambiente_desenha(motor, tmp_path, nome):
    antes = video(motor, tmp_path / "a")
    com = video(motor, tmp_path / "b", s01={"ambiente": nome})
    t = meio(antes, "S01")

    assert diferente(antes.quadro(t), com.quadro(t), limiar=6)


# ------------------------------------------------------------------ foto
def pasta_com_foto(tmp_path, nome="pasta"):
    pasta = tmp_path / nome
    (pasta / "fotos").mkdir(parents=True)
    foto = Image.new("RGB", (900, 600), (30, 90, 160))
    for x in range(0, 900, 60):
        foto.paste((220, 60, 40), (x, 0, x + 30, 600))
    foto.save(pasta / "fotos" / "pompeu.jpg")
    (pasta / "fotos" / "creditos.json").write_text(json.dumps({"Pompey the Great.jpg": {
        "arquivo": "pompeu.jpg", "autor": "teste", "licenca": "Public domain", "pagina": ""}}), encoding="utf-8")
    return pasta


FOTO = {"tipo": "foto", "imagem": "Pompey the Great.jpg", "legenda": "POMPEU", "em": "S01+0.3", "y": 900}


def test_a_foto_entra_num_quadro_no_meio_da_tela(motor, tmp_path):
    pasta = pasta_com_foto(tmp_path)
    sem = video(motor, tmp_path / "sem")
    com = video(motor, pasta, elementos=[FOTO])
    (foto,) = [e for e in com.elems if e.s["tipo"] == "foto"]
    t = foto.t0 + 1.0

    assert diferente(sem.quadro(t), com.quadro(t), caixa=(200, 600, 880, 1200))  # o quadro no meio
    assert not diferente(sem.quadro(t), com.quadro(t), caixa=(0, 1450, 1080, 1920), limiar=3)  # longe da legenda
    assert diferente(com.quadro(t), com.quadro(t + 1.0), caixa=(300, 700, 780, 1100), limiar=4)  # o zoom lento por dentro


def test_a_foto_sai_em_cor_e_o_sepia_so_quando_pedido(motor, tmp_path):
    """Tarefa 52 (pedido do Wedson em 10/11: "nada de fotos muito antigas"): o padrão é a foto em cor, viva como ela é;
    o tratamento "antigo" (papel e tinta, sépia) só quando a cena pede a gravura."""
    padrao = video(motor, pasta_com_foto(tmp_path), elementos=[FOTO])
    antigo = video(motor, pasta_com_foto(tmp_path, "antigo"), elementos=[{**FOTO, "tratamento": "antigo"}])
    (foto,) = [e for e in padrao.elems if e.s["tipo"] == "foto"]
    t = foto.t0 + 1.0
    caixa = (440, 820, 640, 980)
    r_p, g_p, b_p = media(padrao.quadro(t), caixa)
    r_a, g_a, b_a = media(antigo.quadro(t), caixa)

    assert max(r_a, g_a, b_a) - min(r_a, g_a, b_a) < max(r_p, g_p, b_p) - min(r_p, g_p, b_p)  # o padrão tem cor
    assert r_a >= b_a  # o antigo puxa para o sépia
    assert max(r_p, g_p, b_p) - min(r_p, g_p, b_p) > 40  # a cor da foto aparece, não lavada


def test_foto_que_falta_para_o_motor_com_o_aviso(motor, tmp_path):
    with pytest.raises(SystemExit):
        video(motor, tmp_path / "vazia", elementos=[FOTO])


# ------------------------------------------------------------------ impacto
def test_o_impacto_treme_o_mapa_e_pisca_na_palavra(motor, tmp_path):
    sem = video(motor, tmp_path / "a")
    com = video(motor, tmp_path / "b", elementos=[{"tipo": "impacto", "em": ":problema"}])
    (imp,) = [e for e in com.elems if e.s["tipo"] == "impacto"]

    assert diferente(sem.quadro(imp.t0 + 0.05), com.quadro(imp.t0 + 0.05))  # o clarão
    assert diferente(sem.quadro(imp.t0 + 0.3), com.quadro(imp.t0 + 0.3))  # o tremor
    assert not diferente(sem.quadro(imp.t0 + 1.5), com.quadro(imp.t0 + 1.5), limiar=1)  # e passa
    assert any("/boom/" in e[1] for e in com.sfx())  # tarefa 67: o tremor leva o boom (em todos os visuais, desde 12/11)
