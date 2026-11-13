"""Tarefa 90, o Atlas 2.0, passo 4: o título palavra por palavra (13/11). No Short de referência, a pergunta do gancho
aparece escrita junto com a voz, uma palavra de cada vez, e o nome do país vem com a bandeira dentro das letras. Só no
Atlas 2.0, e só no título que a fala diz; o título que a fala não diz (o ano, o nome de uma lista) entra inteiro, como no
Atlas. No laço, a primeira palavra já está no primeiro quadro, e a emenda continua sem pulo."""
import importlib.util

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento

GANCHO = "Por que a Bolívia tem Marinha, se não tem mar? Comece pelo mapa."
TITULO = {"tipo": "titulo", "texto": "POR QUE A BOLÍVIA\nTEM MARINHA?", "em": "S01", "y": 300}


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_atlas2_titulo", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def video(m, tmp_path, tema, titulo=TITULO, texto=GANCHO, laco=False, nome=None):
    p = {"titulo": "Título", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": tema, "laco": laco,
         "cenas": [{"id": "S01", "texto": texto, "camera": [-64.8, -17.0, 1.2], "elementos": [dict(titulo)]},
                   {"id": "S02", "texto": "Até 1879, a Bolívia tinha costa no Pacífico.", "camera": [-68.0, -21.0, 2.0],
                    "elementos": []}]}
    pasta = tmp_path / (nome or f"{tema}{'-laco' if laco else ''}")
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def falada(v, palavra):
    return next(s for w, s, e in v.L.palavras["S01"] if w.lower().strip(",.?!") == palavra)


def faixa_do_titulo(v, t):
    return np.asarray(v.quadro(t).convert("RGB"), dtype=float)[150:450]


def test_cada_palavra_do_titulo_tem_o_tempo_em_que_e_dita(m, tmp_path):
    v = video(m, tmp_path, "atlas2")
    e = v.elems[0]

    assert e.tempos is not None and len(e.tempos) == 6
    assert e.tempos[3] == pytest.approx(falada(v, "bolívia"))
    assert e.tempos[5] == pytest.approx(falada(v, "marinha"))
    assert all(b >= a for a, b in zip(e.tempos, e.tempos[1:]))


def test_a_palavra_aparece_quando_a_voz_a_diz(m, tmp_path):
    v = video(m, tmp_path, "atlas2")
    antes, depois = falada(v, "marinha") - 0.08, falada(v, "marinha") + 0.35

    mudou = float(np.mean(np.abs(faixa_do_titulo(v, antes) - faixa_do_titulo(v, depois))))
    assert mudou > 1.0  # "MARINHA?" entrou


def test_no_atlas_o_titulo_entra_inteiro(m, tmp_path):
    """No Atlas, o título inteiro já está na tela antes de a voz dizer "Marinha" (medido contra o mesmo vídeo sem o título,
    porque lá a câmera continua avançando)."""
    v = video(m, tmp_path, "atlas")
    sem = video(m, tmp_path, "atlas", titulo={"tipo": "escurecer", "em": "S02", "ate": "S02+0.5"}, nome="atlas-sem")
    antes, depois = falada(v, "marinha") - 0.08, falada(v, "marinha") + 0.35

    assert getattr(v.elems[0], "tempos", None) is None
    d_antes = float(np.mean(np.abs(faixa_do_titulo(v, antes) - faixa_do_titulo(sem, antes))))
    d_depois = float(np.mean(np.abs(faixa_do_titulo(v, depois) - faixa_do_titulo(sem, depois))))
    assert d_antes > 1.0 and d_antes == pytest.approx(d_depois, rel=0.15)


def test_o_titulo_que_a_fala_nao_diz_entra_inteiro(m, tmp_path):
    v = video(m, tmp_path, "atlas2", titulo={"tipo": "titulo", "texto": "1879 · GUERRA", "em": "S01"}, nome="ano")

    assert v.elems[0].tempos is None


def test_o_nome_do_pais_vem_com_a_bandeira_dentro(m, tmp_path):
    v = video(m, tmp_path, "atlas2")
    f = m.fonte("legenda", 120)
    a = np.asarray(m.palavra_moderna("BOLÍVIA", f, bandeira=m.bandeira_de("Bolívia")).convert("RGB"), dtype=int)
    b = np.asarray(m.palavra_moderna("MARINHA", f).convert("RGB"), dtype=int)

    vermelho = lambda x: ((x[..., 0] > 180) & (x[..., 1] < 90) & (x[..., 2] < 90)).sum()
    verde = lambda x: ((x[..., 1] > 100) & (x[..., 0] < 80) & (x[..., 2] < 110)).sum()
    assert vermelho(a) > 500 and verde(a) > 500
    assert vermelho(b) == 0 and verde(b) == 0  # a palavra que não é país sai branca
    assert v.elems[0].tempos is not None


def test_no_laco_a_primeira_palavra_ja_esta_no_primeiro_quadro_e_a_emenda_fecha(m, tmp_path):
    v = video(m, tmp_path, "atlas2", laco=True)
    sem_titulo = video(m, tmp_path, "atlas2", titulo={"tipo": "escurecer", "em": "S02", "ate": "S02+0.5"}, laco=True,
                       nome="sem")

    primeiro = faixa_do_titulo(v, 0.0)
    assert float(np.mean(np.abs(primeiro - faixa_do_titulo(sem_titulo, 0.0)))) > 0.3  # o "POR" já está lá
    ultimo, comeco = v.quadro(v.L.total - 1 / 30), v.quadro(0.0)
    assert float(np.mean(np.abs(np.asarray(ultimo, float) - np.asarray(comeco, float)))) < 2.0


def test_o_titulo_do_ano_com_o_complemento_embaixo(m, tmp_path):
    """Tarefa 94 (o modelo da Bolívia: "1879 · Guerra do Pacífico"): no Atlas 2.0, o título que a fala não diz pode ter o
    complemento menor embaixo, entre duas linhas; no Atlas, ele continua como era."""
    ano = {"tipo": "titulo", "texto": "1879", "complemento": "GUERRA DO PACÍFICO", "em": "S01", "y": 300}
    v = video(m, tmp_path, "atlas2", titulo=ano, nome="ano2")
    so_o_ano = video(m, tmp_path, "atlas2", titulo={**ano, "complemento": None}, nome="ano-sozinho")
    e = v.elems[0]
    caixa = lambda vv: next(b for d, b in vv.medir(1.0)[0] if d != "legenda")

    assert e.tempos is None  # a fala não diz "1879": entra inteiro
    com, sem = caixa(v), caixa(so_o_ano)
    assert (com[3] - com[1]) > (sem[3] - sem[1]) + 30  # o complemento embaixo
    im = np.asarray(e.com_complemento(m.fonte("legenda", 120)).convert("RGBA"), dtype=int)
    quente = (im[..., 0] > 230) & (im[..., 1] > 200) & (im[..., 2] < 200) & (im[..., 2] > 120) & (im[..., 3] > 200)
    assert quente.sum() > 300  # as letras e as linhas na cor do complemento
