"""12/11, pedido do Wedson: "que o final dele encaixe com o começo, ou seja, o frame ali que pareça que o vídeo acabou, mas na
verdade ele reiniciou e a pessoa nem percebeu"; "a imagem, a transição e o contexto e o frame devem ficar tão bem
sincronizados que a pessoa nem perceba que o vídeo reiniciou".

Com "laco": true no projeto (o painel põe em todo Short novo), o motor:
- encurta a folga depois da última palavra (era 1,2 s: o vídeo parecia travar antes de acabar);
- funde os últimos instantes no primeiro quadro do vídeo: o último quadro é o primeiro, e a emenda some;
- emenda a música: ela não some no fim nem entra devagar no começo; o fim toca o trecho que leva ao começo.
Sem "laco", nada muda: os vídeos já feitos e o vídeo longo continuam como eram."""
import importlib.util
import wave

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ
from tests.motores.test_motor_som_do_atlas import banda, gravar

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_laco", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    motor.recorte_do_mundo = lambda lon0, lon1, lat0, lat1: motor.Image.new("RGB", (8, 8))  # a base não importa aqui
    return motor


def projeto(laco):
    cenas = [{"id": "S01", "texto": "Como Roma secou um lago para plantar o trigo?", "camera": [-60.0, -20.0, 1.5],
              "elementos": [{"tipo": "titulo", "texto": "LAGO", "em": "S01"}]},
             {"id": "S02", "texto": "E tudo volta à mesma pergunta:", "camera": [-40.0, -10.0, 1.5],
              "elementos": [{"tipo": "titulo", "texto": "TRIGO", "em": "S02"}]}]
    p = {"titulo": "Laço", "arquivo_saida": "l.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165, "legendas": True,
         "tema": "satelite", "respiro_final": 1.2, "cenas": cenas}
    return {**p, "laco": True} if laco else p


def diferenca(a, b):
    return float(np.mean(np.abs(np.asarray(a.convert("RGB"), dtype=float) - np.asarray(b.convert("RGB"), dtype=float))))


def test_no_laco_o_ultimo_quadro_e_o_primeiro_e_nao_sobra_tempo_parado(m, tmp_path):
    (tmp_path / "com").mkdir(); (tmp_path / "sem").mkdir()
    com = m.Video(projeto(True), m.Linha(projeto(True), str(tmp_path / "com"), teste=True))
    sem = m.Video(projeto(False), m.Linha(projeto(False), str(tmp_path / "sem"), teste=True))

    def ultimo(v):
        return v.quadro(v.L.total - 1 / 30)

    assert diferenca(ultimo(com), com.quadro(0.0)) < 2.0  # a emenda some
    assert diferenca(ultimo(sem), sem.quadro(0.0)) > 5.0  # sem laço, o fim é outra imagem, como sempre
    assert com.L.total - com.L.palavras["S02"][-1][2] <= 0.4  # sem o 1,2 s parado depois da última palavra
    assert sem.L.total - sem.L.palavras["S02"][-1][2] >= 1.1


def ruido(caminho, segundos, taxa=24000):
    """A trilha de teste: ruído, que não se cancela quando dois trechos dela se misturam."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    x = (np.random.default_rng(7).uniform(-0.3, 0.3, int(taxa * segundos)) * 32000).astype(np.int16)
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(taxa); w.writeframes(x.tobytes())


def test_no_laco_a_musica_nao_some_no_fim_nem_entra_devagar_no_comeco(m, tmp_path):
    niveis = {}
    for laco in (True, False):
        pasta = tmp_path / ("com" if laco else "sem")
        gravar(pasta / "audio" / "S01.wav", 1.5, [(0.0, 1.2, 300, 0.5)])
        gravar(pasta / "audio" / "S02.wav", 1.5, [(0.0, 1.2, 300, 0.5)])
        ruido(pasta / "musica" / "trilha.wav", 15.0)
        proj = projeto(laco)
        v = m.Video(proj, m.Linha(proj, str(pasta), teste=False))
        saida = pasta / "_render" / "audio_final.wav"
        saida.parent.mkdir(parents=True, exist_ok=True)
        m.montar_audio(m.ffmpeg_bin(), v.proj, str(pasta), v.L, v, str(saida), False)
        with wave.open(str(saida)) as w:
            taxa, canais = w.getframerate(), w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, canais)[:, 0].astype(float)
        total = len(x) / taxa
        niveis[laco] = (banda(x, taxa, 0.0, 0.15, 5000), banda(x, taxa, total - 0.15, total, 5000))

    (com_inicio, com_fim), (sem_inicio, sem_fim) = niveis[True], niveis[False]
    assert abs(com_inicio - com_fim) < 6.0, niveis  # o fim e o começo no mesmo nível: a emenda não se ouve
    assert com_fim > sem_fim + 10.0, niveis  # sem laço, a música some no fim, como sempre
    assert com_inicio > sem_inicio + 6.0, niveis  # e entra devagar no começo


def projeto_com_globo(laco):
    p = projeto(laco)
    p["cenas"][0]["globo"] = {"de": [-150.0, 10.0], "dur": 2.0}
    p["cenas"][0]["texto"] = "Como Roma secou um lago enorme para plantar o trigo do império inteiro?"
    p["cenas"][1]["texto"] = "Dois mil anos depois, a mesma terra ainda dá trigo. E tudo volta à mesma pergunta:"
    return p


def escuro(im):
    """A fração da tela quase preta: o espaço em volta do globo."""
    a = np.asarray(im.convert("L"), dtype=float)
    return float(np.mean(a < 30))


def test_a_abertura_ja_comeca_no_globo_e_o_laco_volta_a_ele_como_uma_viagem(m, tmp_path):
    """12/11, pedido do Wedson: "essa transição do final para o começo não deve ser brusca, deve fazer sentido, uma conexão
    com a outra". O vídeo que abre no globo mostrava o mapa plano do destino nos primeiros 0,3 s e só então pulava para o
    planeta: no laço, esse pulo cairia na emenda. Agora o globo está na tela desde o primeiro quadro, e no fim, enquanto a
    voz diz a ponte, a câmera se afasta até o planeta inteiro e gira até o ponto de onde a abertura parte."""
    (tmp_path / "com").mkdir(); (tmp_path / "sem").mkdir()
    com = m.Video(projeto_com_globo(True), m.Linha(projeto_com_globo(True), str(tmp_path / "com"), teste=True))
    sem = m.Video(projeto_com_globo(False), m.Linha(projeto_com_globo(False), str(tmp_path / "sem"), teste=True))
    abertura = com.globos["S01"]["t0"]

    assert escuro(com.quadro(0.0)) > 0.3 and diferenca(com.quadro(0.0), com.quadro(abertura + 0.02)) < 4.0  # sem o pisca
    assert com.globo_em(com.L.total - 0.9) is not None  # na ponte, a câmera já está voltando ao planeta
    assert sem.globo_em(sem.L.total - 0.9) is None  # sem laço, o fim fica no mapa, como sempre
    assert diferenca(com.quadro(com.L.total - 1 / 30), com.quadro(0.0)) < 2.0  # e o último quadro é o primeiro
