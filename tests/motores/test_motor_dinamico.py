"""Tarefa 104: o motor de edição com a qualidade do Material dinâmico (a v3 do vídeo do Hookshot, da Edilaine): o vídeo
longo em 1440p ou 4K e o Short em 1080x1920, a 60 quadros; o efeito sonoro no instante certo, vindo da mídia comum do
perfil; o cartão, o emoji e o flash de entrada na tela; o som do jogo baixo por baixo da voz; o corte vertical centrado
onde a ação está."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from servidor import material
from tests.motores.conftest import MOTOR_EDICAO, rodar

pytestmark = pytest.mark.lento
FONTE_DE_EMOJI = Path(r"C:\Windows\Fonts\seguiemj.ttf")


@pytest.fixture(scope="module")
def base(tmp_path_factory, ambiente):
    """O material sintético do --teste: fala.mp4 (1280x720, com um tom), coliseu.jpg e trilha.wav."""
    pasta = tmp_path_factory.mktemp("base")
    r = rodar(MOTOR_EDICAO, [pasta, "--teste", "--formato", "longo", "--rapido"], ambiente)
    assert r.returncode == 0, r.stdout[-2000:]
    return pasta / "_teste" / "material"


def video(tmp_path, base, ambiente, roteiro: dict, *args, nome="v") -> Path:
    pasta = tmp_path / nome
    shutil.copytree(base, pasta / "material")
    comum = tmp_path / "estudio" / material.MIDIA_COMUM / "efeitos_sonoros"
    if not comum.exists():
        comum.mkdir(parents=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=880:d=0.4", str(comum / "ding.wav")],
                       env=ambiente, check=True)
    material.gravar_midia_comum(pasta, comum.parent)
    (pasta / "roteiro-de-edicao.json").write_text(json.dumps({"titulo": "Dinâmico", "arquivo_saida": "d.mp4", **roteiro},
                                                             ensure_ascii=False), encoding="utf-8")
    r = rodar(MOTOR_EDICAO, [pasta, "--cpu", *args], ambiente)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    return pasta


def medidas(arquivo: Path, ambiente) -> tuple[int, int, float]:
    info = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(arquivo)], env=ambiente, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stderr
    m = re.search(r"Video: [^\n]*?, (\d{3,5})x(\d{3,5})[^\n]*?, ([\d.]+) fps", info)
    return int(m.group(1)), int(m.group(2)), round(float(m.group(3)))  # num vídeo curto, a média sai 60,03


def volume(arquivo: Path, ambiente, de: float, dur: float) -> float:
    """O volume médio (dB) do som do vídeo nesse pedaço."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(de), "-t", str(dur), "-i", str(arquivo), "-vn", "-af",
                        "volumedetect", "-f", "null", "-"], env=ambiente, capture_output=True, text=True, encoding="utf-8",
                       errors="replace").stderr
    m = re.search(r"mean_volume: (-?[\d.]+|-inf) dB", r)
    return -200.0 if not m or m.group(1) == "-inf" else float(m.group(1))


FOTO = {"id": "T01", "arquivo": "fotos/coliseu.jpg", "dur": 3.0}


def test_o_longo_sai_em_1440_a_60_quadros(tmp_path, base, ambiente):
    pasta = video(tmp_path, base, ambiente, {"formato": "longo", "fps": 60, "altura": 1440, "legenda": False,
                                             "trechos": [{"id": "T01", "arquivo": "gravacoes/fala.mp4", "inicio": 0, "fim": 2}]})

    assert medidas(pasta / "d.mp4", ambiente) == (2560, 1440, 60.0)


def test_o_short_sai_em_1080x1920_a_60_e_a_previa_pela_metade(tmp_path, base, ambiente):
    roteiro = {"formato": "vertical", "fps": 60,
               "trechos": [{"id": "T01", "arquivo": "gravacoes/fala.mp4", "inicio": 0, "fim": 2, "enquadramento": "centro"}]}
    pasta = video(tmp_path, base, ambiente, roteiro)
    video(tmp_path, base, ambiente, roteiro, "--rapido", nome="r")

    assert medidas(pasta / "d.mp4", ambiente) == (1080, 1920, 60.0)
    assert medidas(tmp_path / "r" / "d_rapido.mp4", ambiente) == (540, 960, 60.0)


def test_o_efeito_sonoro_da_midia_comum_toca_no_instante_certo(tmp_path, base, ambiente):
    pasta = video(tmp_path, base, ambiente, {"formato": "vertical", "legenda": False, "trechos": [
        {**FOTO, "sons": [{"arquivo": "comum/efeitos_sonoros/ding.wav", "em": 1.5, "volume": 1.0}]}]})

    antes, durante = volume(pasta / "d.mp4", ambiente, 0.2, 1.0), volume(pasta / "d.mp4", ambiente, 1.55, 0.3)
    assert durante > antes + 30, (antes, durante)


def test_o_som_do_jogo_entra_por_baixo_so_quando_pedido(tmp_path, base, ambiente):
    apoio = {"arquivo": "gravacoes/fala.mp4", "em": 0.0, "dur": 3.0, "layout": "tela-cheia"}
    com_som = video(tmp_path, base, ambiente, {"formato": "longo", "legenda": False,
                                               "trechos": [{**FOTO, "apoio": [{**apoio, "som": 0.5}]}]}, nome="com")
    mudo = video(tmp_path, base, ambiente, {"formato": "longo", "legenda": False,
                                            "trechos": [{**FOTO, "apoio": [apoio]}]}, nome="mudo")

    assert volume(com_som / "d.mp4", ambiente, 0.5, 1.5) > volume(mudo / "d.mp4", ambiente, 0.5, 1.5) + 30


def quadros(pasta: Path) -> list[Image.Image]:
    return [Image.open(p).convert("RGB") for p in sorted((pasta / "quadro-chave").glob("*.png"))]


def diferenca(a: Image.Image, b: Image.Image, caixa) -> float:
    """A diferença média por pixel (0 a 255) entre os dois quadros, nessa caixa."""
    from PIL import ImageChops, ImageStat
    return sum(ImageStat.Stat(ImageChops.difference(a.crop(caixa), b.crop(caixa))).mean) / 3


def test_o_flash_o_cartao_e_o_emoji_aparecem_na_hora(tmp_path, base, ambiente):
    if not FONTE_DE_EMOJI.exists():
        pytest.skip("sem a fonte de emoji do Windows")
    trecho = {**FOTO, "transicao": "flash",
              "textos": [{"texto": "120 FPS", "destaque": "120", "em": 1.0, "dur": 1.5, "posicao": "alto"}],
              "emojis": [{"emoji": "🔥", "em": 1.0, "dur": 1.5, "x": 0.5, "y": 0.7, "tam": 0.2}]}
    pasta = video(tmp_path, base, ambiente, {"formato": "vertical", "legenda": False, "trechos": [trecho]},
                  "--quadros", "0.0,0.6,1.6")
    inicio, sem_nada, com_tudo = quadros(pasta)

    branco = sum(inicio.resize((1, 1)).getpixel((0, 0))) / 3
    assert branco > 200  # o flash branco abre o trecho
    assert diferenca(sem_nada, com_tudo, (0, 0, 1080, 600)) > 8  # o cartão, no alto
    assert diferenca(sem_nada, com_tudo, (400, 1150, 680, 1550)) > 20  # o emoji, onde foi pedido
    assert diferenca(sem_nada, com_tudo, (0, 1700, 1080, 1920)) < 2  # o resto da tela não muda


def test_a_marca_do_canal_com_fundo_transparente_fica_por_cima_sem_cobrir_a_cena(tmp_path, base, ambiente):
    """O pedido de like da Navi é um vídeo com fundo transparente na mídia comum: só a caixa cobre a cena."""
    quadros_png = tmp_path / "like"
    quadros_png.mkdir()
    for i in range(30):
        im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        im.paste((220, 30, 30, 255), (100, 300, 980, 500))
        im.save(quadros_png / f"{i:03d}.png")
    marca = tmp_path / "estudio" / material.MIDIA_COMUM / "marca_do_canal"
    marca.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", str(quadros_png / "%03d.png"), "-c:v", "qtrle",
                    "-pix_fmt", "argb", str(marca / "like.mov")], env=ambiente, check=True)
    apoio = {"arquivo": "comum/marca_do_canal/like.mov", "em": 0.5, "dur": 1.0, "layout": "tela-cheia"}
    com = quadros(video(tmp_path, base, ambiente, {"formato": "vertical", "legenda": False,
                                                   "trechos": [{**FOTO, "apoio": [apoio]}]}, "--quadros", "1.0", nome="com"))[0]
    sem = quadros(video(tmp_path, base, ambiente, {"formato": "vertical", "legenda": False, "trechos": [FOTO]},
                        "--quadros", "1.0", nome="sem"))[0]

    assert diferenca(com, sem, (100, 300, 980, 500)) > 40  # a caixa aparece
    assert diferenca(com, sem, (0, 700, 1080, 1900)) < 2  # o resto da cena fica como estava


def test_o_foco_do_apoio_muda_o_corte_vertical(tmp_path, base, ambiente):
    def com_foco(foco, nome):
        apoio = {"arquivo": "gravacoes/fala.mp4", "em": 0.0, "dur": 3.0, "layout": "tela-cheia", "foco": foco}
        return quadros(video(tmp_path, base, ambiente, {"formato": "vertical", "legenda": False,
                                                       "trechos": [{**FOTO, "apoio": [apoio]}]}, "--quadros", "1.0", nome=nome))[0]

    esquerda, direita, meio = com_foco(0.0, "e"), com_foco(1.0, "d"), com_foco(0.5, "m")

    assert diferenca(esquerda, direita, (0, 0, 1080, 1920)) > 10
    assert diferenca(meio, esquerda, (0, 0, 1080, 1920)) > 5
