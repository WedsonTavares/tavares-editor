"""Testes de fumaça do motor do documentário, pela linha de comando."""
import pytest
from PIL import Image

from tests.motores.conftest import MOTOR_DOC, eventos, rodar, sondar

pytestmark = pytest.mark.lento


def arquivos_do_motor():
    return sorted(p.name for p in MOTOR_DOC.parent.iterdir())


def test_modo_teste_monta_na_pasta_indicada_sem_internet_nem_voicestudio(documentario_minimo, ambiente):
    antes = arquivos_do_motor()

    r = rodar(MOTOR_DOC, [documentario_minimo, "--teste"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    largura, altura, duracao = sondar(documentario_minimo / "_teste" / "teste_longo.mp4", ambiente)
    assert (largura, altura) == (1920, 1080)
    assert 5 <= duracao <= 15  # 16 palavras a ~170 por minuto, mais as pausas
    assert arquivos_do_motor() == antes  # nada escrito ao lado do motor


def test_modo_teste_nao_toca_nos_arquivos_de_verdade(documentario_minimo, ambiente):
    rodar(MOTOR_DOC, [documentario_minimo, "--teste", "--rapido"], ambiente)

    assert sorted(p.name for p in documentario_minimo.iterdir()) == ["_teste", "narracao", "projeto.json"]


def test_progresso_json_avisa_cada_fase_e_o_arquivo_pronto(documentario_minimo, ambiente):
    r = rodar(MOTOR_DOC, [documentario_minimo, "--teste", "--rapido", "--progresso-json"], ambiente)

    assert r.returncode == 0, r.stderr[-2000:]
    ev = eventos(r.stdout)
    fases = [e["fase"] for e in ev]
    assert "imagens" in fases and "cenas" in fases
    cenas = [e for e in ev if e["fase"] == "cenas"]
    assert cenas[-1]["feito"] == cenas[-1]["total"]
    assert ev[-1]["fase"] == "pronto"
    assert ev[-1]["arquivo"].endswith("teste_longo_rapido.mp4")


def test_quadro_chave_gera_capa_e_grade_com_todas_as_imagens(documentario_minimo, ambiente):
    r = rodar(MOTOR_DOC, [documentario_minimo, "--quadro-chave", "--teste"], ambiente)

    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    capa = documentario_minimo / "_teste" / "quadro-chave" / "capa.jpg"
    grade = documentario_minimo / "_teste" / "quadro-chave" / "grade.jpg"
    assert Image.open(capa).size == (1280, 720)
    assert Image.open(grade).width >= 960
    assert not list(documentario_minimo.rglob("*.mp4"))


def test_rodar_de_novo_continua_com_as_cenas_ja_renderizadas(documentario_minimo, ambiente):
    args = [documentario_minimo, "--teste", "--rapido", "--progresso-json"]
    assert rodar(MOTOR_DOC, args, ambiente).returncode == 0

    r = rodar(MOTOR_DOC, args, ambiente)

    primeiro = next(e for e in eventos(r.stdout) if e["fase"] == "cenas")
    assert primeiro["feito"] == primeiro["total"] > 0


def test_sem_projeto_sai_com_evento_de_erro(tmp_path, ambiente):
    r = rodar(MOTOR_DOC, [tmp_path, "--teste", "--progresso-json"], ambiente)

    assert r.returncode != 0
    erro = eventos(r.stdout)[-1]
    assert erro["fase"] == "erro" and "projeto.json" in erro["mensagem"]


def test_o_botao_de_like_entra_na_palavra_com_o_clique_e_o_som(documentario_minimo, ambiente):
    """Tarefa 31: o "curtir" do projeto põe o botão de like no instante da palavra, no canto de baixo à direita (sem tapar
    o assunto), com o pop da entrada e o tique do clique; o resto do vídeo fica igual."""
    import json
    import re
    import shutil
    import subprocess
    from PIL import ImageChops
    sem = documentario_minimo.parent / "sem-botao"
    shutil.copytree(documentario_minimo, sem)
    projeto = json.loads((documentario_minimo / "projeto.json").read_text(encoding="utf-8"))
    projeto["curtir"] = {"secao": "01", "em": "Palavras"}
    (documentario_minimo / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
    for pasta in (documentario_minimo, sem):
        r = rodar(MOTOR_DOC, [pasta, "--teste", "--rapido"], ambiente)
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    t = json.loads((documentario_minimo / "_teste" / "_montagem" / "curtir.json").read_text(encoding="utf-8"))["t"]

    def quadro(pasta, quando):
        destino = pasta / f"q{quando:.2f}.png"
        subprocess.run(["ffmpeg", "-y", "-ss", f"{quando:.3f}", "-i", str(pasta / "_teste" / "teste_longo_rapido.mp4"),
                        "-frames:v", "1", str(destino)], env=ambiente, capture_output=True, check=True)
        return Image.open(destino).convert("RGB")

    def pico(pasta, de, ate):
        r = subprocess.run(["ffmpeg", "-ss", f"{de:.3f}", "-t", f"{ate - de:.3f}", "-i", str(pasta / "_teste" / "teste_longo_rapido.mp4"),
                            "-vn", "-af", "volumedetect", "-f", "null", "-"], env=ambiente, capture_output=True, text=True)
        return float(re.search(r"max_volume: (-?[\d.]+|-inf) dB", r.stderr).group(1).replace("-inf", "-200"))

    assert 2.0 < t < 4.0  # "palavras" fica pelo meio da fala de uns 6 segundos
    for quando in (t + 0.3, t + 1.0):  # antes e depois do clique
        diferenca = ImageChops.difference(quadro(documentario_minimo, quando), quadro(sem, quando)).convert("L")
        marcado = diferenca.point(lambda v: 255 if v > 40 else 0).getbbox()
        assert marcado is not None and marcado[0] > 1280 * 0.6 and marcado[1] > 720 * 0.5, marcado  # só no canto de baixo
    assert ImageChops.difference(quadro(documentario_minimo, t - 0.6), quadro(sem, t - 0.6)).convert("L").point(
        lambda v: 255 if v > 40 else 0).getbbox() is None  # antes da palavra, nada
    assert pico(documentario_minimo, t, t + 0.9) > -40 > pico(sem, t, t + 0.9)  # o pop e o tique (a narração de teste é muda)


def test_o_botao_do_documentario_tambem_pede_a_inscricao(documentario_minimo, ambiente):
    """Tarefa 43: depois do clique no CURTIR, entra o INSCREVA-SE embaixo dele, no mesmo canto. Com "inscrever": false,
    o botão é o de antes (sai em 1,6 s)."""
    import json
    import shutil
    import subprocess
    from PIL import ImageChops
    so_like = documentario_minimo.parent / "so-like"
    sem = documentario_minimo.parent / "sem-botao"
    shutil.copytree(documentario_minimo, so_like)
    shutil.copytree(documentario_minimo, sem)
    for pasta, curtir in ((documentario_minimo, {"secao": "01", "em": "Palavras"}),
                          (so_like, {"secao": "01", "em": "Palavras", "inscrever": False})):
        projeto = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
        projeto["curtir"] = curtir
        (pasta / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")
    for pasta in (documentario_minimo, so_like, sem):
        r = rodar(MOTOR_DOC, [pasta, "--teste", "--rapido"], ambiente)
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    t = json.loads((documentario_minimo / "_teste" / "_montagem" / "curtir.json").read_text(encoding="utf-8"))["t"]

    def quadro(pasta, quando):
        destino = pasta / f"q{quando:.2f}.png"
        subprocess.run(["ffmpeg", "-y", "-ss", f"{quando:.3f}", "-i", str(pasta / "_teste" / "teste_longo_rapido.mp4"),
                        "-frames:v", "1", str(destino)], env=ambiente, capture_output=True, check=True)
        return Image.open(destino).convert("RGB")

    def marcado(pasta, quando):
        return ImageChops.difference(quadro(pasta, quando), quadro(sem, quando)).convert("L").point(
            lambda v: 255 if v > 40 else 0).getbbox()

    depois = marcado(documentario_minimo, t + 1.8)  # o INSCREVA-SE (ou o INSCRITO) ainda na tela
    assert depois is not None and depois[0] > 1280 * 0.6 and depois[1] > 720 * 0.5, depois  # no canto de baixo
    assert marcado(so_like, t + 1.8) is None  # o botão de antes já saiu


def test_o_botao_do_meio_do_video_pode_entrar_em_silencio(documentario_minimo, ambiente):
    """Tarefa 46 (pedido do Wedson, 10/11: o pedido de like falado no meio fazia as pessoas saírem): no meio do vídeo, só o
    botão na tela, sem som ("som": false); o pedido falado fica no fim."""
    import json
    import re
    import subprocess
    projeto = json.loads((documentario_minimo / "projeto.json").read_text(encoding="utf-8"))
    projeto["curtir"] = {"secao": "01", "em": "Palavras", "som": False}
    (documentario_minimo / "projeto.json").write_text(json.dumps(projeto, ensure_ascii=False), encoding="utf-8")

    r = rodar(MOTOR_DOC, [documentario_minimo, "--teste", "--rapido"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    t = json.loads((documentario_minimo / "_teste" / "_montagem" / "curtir.json").read_text(encoding="utf-8"))["t"]
    mudo = subprocess.run(["ffmpeg", "-ss", f"{t:.3f}", "-t", "2.4", "-i", str(documentario_minimo / "_teste" / "teste_longo_rapido.mp4"),
                           "-vn", "-af", "volumedetect", "-f", "null", "-"], env=ambiente, capture_output=True, text=True)
    pico = float(re.search(r"max_volume: (-?[\d.]+|-inf) dB", mudo.stderr).group(1).replace("-inf", "-200"))
    assert pico < -40  # nem o pop nem o clique (a narração de teste é muda)


def test_a_musica_abaixa_quando_a_voz_fala(documentario_minimo, ambiente):
    """Tarefa 67 (pedido do Wedson em 12/11: os sons novos "em todos"): como no mapa, a música do documentário abaixa
    quando a voz fala e volta nas pausas. A voz de teste fala de 4 a 5,5 s (longe da entrada e da saída da música)."""
    import subprocess
    import numpy as np
    from tests.motores.test_motor_som_do_atlas import banda, gravar
    gravar(documentario_minimo / "_teste" / "_montagem" / "audio_teste" / "01.wav", 12.0, [(4.0, 5.5, 300, 0.5)])
    gravar(documentario_minimo / "musica" / "trilha.wav", 20.0, [(0.0, 20.0, 5000, 0.5)])

    r = rodar(MOTOR_DOC, [documentario_minimo, "--teste", "--rapido"], ambiente)

    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    bruto = subprocess.run(["ffmpeg", "-v", "error", "-i", str(documentario_minimo / "_teste" / "teste_longo_rapido.mp4"),
                            "-vn", "-ac", "1", "-ar", "48000", "-f", "s16le", "-"], env=ambiente, capture_output=True).stdout
    x = np.frombuffer(bruto, dtype=np.int16).astype(float)
    falando, pausa = banda(x, 48000, 4.2, 5.3, 5000), banda(x, 48000, 6.6, 8.0, 5000)
    assert pausa - falando >= 4.0, (falando, pausa)
