"""Tarefas 103 e 104: o roteiro de edição do Material dinâmico. Os campos novos (os 60 quadros, a altura do vídeo longo,
os efeitos sonoros, os cartões, os emojis, a transição e o som e o foco do apoio) e a mídia comum do perfil (a marca do
canal, os sons e os emojis, pelo caminho "comum/…"). Tudo é opcional: o roteiro de hoje continua valendo."""
import copy

import pytest

from servidor import material
from servidor.roteiro_de_edicao import RoteiroInvalido, validar
from tests.servidor.apoio import wav_mudo
from tests.servidor.test_roteiro_de_edicao import ROTEIRO, gravar, pasta_com_material


def com_midia_comum(tmp_path, pasta):
    comum = tmp_path / "estudio" / material.MIDIA_COMUM
    (comum / "efeitos_sonoros").mkdir(parents=True)
    wav_mudo(comum / "efeitos_sonoros" / "navi.wav", segundos=1.0)
    (comum / "emojis").mkdir()
    (comum / "emojis" / "fogo.png").write_bytes(b"x")
    material.gravar_midia_comum(pasta, comum)
    return comum


def dinamico(**extra):
    r = copy.deepcopy(ROTEIRO)
    r["formato"] = "longo"
    r["trechos"][0].update(
        transicao="flash",
        sons=[{"arquivo": "comum/efeitos_sonoros/navi.wav", "em": 1.0, "volume": 0.8}],
        textos=[{"texto": "120 FPS", "em": 1.0, "dur": 2.0, "posicao": "alto", "destaque": "120"}],
        emojis=[{"emoji": "🔥", "em": 0.5, "dur": 1.0, "x": 0.8, "y": 0.2}, {"arquivo": "comum/emojis/fogo.png", "em": 2.0, "dur": 1.0}],
        apoio=[{"arquivo": "gravacoes/camera.mp4", "em": 0.5, "dur": 2.0, "layout": "tela-cheia", "som": 0.2, "foco": 0.3}])
    r.update(extra)
    return r


def test_os_campos_do_dinamico_e_a_midia_comum_passam(tmp_path):
    pasta = pasta_com_material(tmp_path)
    com_midia_comum(tmp_path, pasta)
    gravar(pasta, dinamico(fps=60, altura=2160))

    roteiro = validar(pasta)

    assert (roteiro.fps, roteiro.altura, roteiro.trechos[0].transicao) == (60, 2160, "flash")
    assert {"comum/efeitos_sonoros/navi.wav", "comum/emojis/fogo.png"} <= set(roteiro.arquivos())
    assert roteiro.trechos[0].apoio[0].som == 0.2 and roteiro.trechos[0].apoio[0].foco == 0.3


def test_o_roteiro_de_hoje_continua_com_os_padroes_de_antes(tmp_path):
    pasta = pasta_com_material(tmp_path)
    gravar(pasta, ROTEIRO)

    roteiro = validar(pasta)

    assert (roteiro.fps, roteiro.altura) == (30, 1080)
    t = roteiro.trechos[0]
    assert (t.transicao, t.sons, t.textos, t.emojis) == ("corte", [], [], [])
    assert (t.apoio[0].som, t.apoio[0].foco) == (0, 0.5)


@pytest.mark.parametrize("mudanca, achado", [
    (lambda r: r["trechos"][0].update(sons=[{"arquivo": "comum/efeitos_sonoros/nao_tem.wav", "em": 1.0}]), "nao_tem.wav"),
    (lambda r: r["trechos"][0].update(sons=[{"arquivo": "fotos/coliseu.jpg", "em": 1.0}]), "áudio"),
    (lambda r: r["trechos"][0].update(sons=[{"arquivo": "comum/efeitos_sonoros/navi.wav", "em": 9.0}]), "passa do fim"),
    (lambda r: r["trechos"][0].update(emojis=[{"em": 1.0, "dur": 1.0}]), "emoji"),
    (lambda r: r["trechos"][0].update(emojis=[{"arquivo": "comum/emojis/fogo.mp3", "em": 1.0, "dur": 1.0}]), "imagem"),
    (lambda r: r["trechos"][0].update(textos=[{"texto": " ", "em": 1.0, "dur": 1.0}]), "vazio"),
    (lambda r: r["trechos"][0].update(textos=[{"texto": "OI", "em": 5.0, "dur": 2.0}]), "passa do fim"),
    (lambda r: r["trechos"][0].update(transicao="espiral"), "transicao"),
    (lambda r: r.update(fps=24), "fps"),
    (lambda r: r.update(formato="vertical", altura=1440), "1080x1920"),
])
def test_o_que_o_dinamico_recusa_vem_com_o_motivo(tmp_path, mudanca, achado):
    pasta = pasta_com_material(tmp_path)
    com_midia_comum(tmp_path, pasta)
    roteiro = dinamico()
    mudanca(roteiro)
    gravar(pasta, roteiro)

    with pytest.raises(RoteiroInvalido, match=achado):
        validar(pasta)


def test_sem_a_midia_comum_o_caminho_comum_e_recusado(tmp_path):
    pasta = pasta_com_material(tmp_path)
    gravar(pasta, dinamico())

    with pytest.raises(RoteiroInvalido, match="mídia comum"):
        validar(pasta)


def test_a_midia_comum_do_perfil_fica_anotada_no_material(tmp_path):
    pasta = pasta_com_material(tmp_path)
    comum = com_midia_comum(tmp_path, pasta)

    assert material.pasta_comum(pasta) == comum.resolve()
    assert material.arquivo_do_material(pasta, "comum/emojis/fogo.png") == comum.resolve() / "emojis" / "fogo.png"
    assert material.arquivo_do_material(pasta, "fotos/coliseu.jpg") == pasta / "material" / "fotos" / "coliseu.jpg"
