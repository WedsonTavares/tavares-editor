"""Tarefa 109: os olhos da decupagem do Material dinâmico. Pedido do Wedson (14/11): "pode fazer, mas sem mexer no que não
precisa". Na v3 do vídeo do Hookshot, cada frase ganhou a imagem certa porque a sessão do Zelda fez um índice de miniaturas
das gravações. Aqui a 6M faz as folhas da gameplay (uma miniatura a cada 2 s, pelos quadros-chave, com o tempo no
arquivo), a decupagem escolhe a imagem de cada frase olhando as folhas, e depois revisa a folha da edição: o que aparece na
tela no meio de cada trecho, com a fala. Os outros estilos não mudam."""
import json
import subprocess
from pathlib import Path

from PIL import Image

from servidor import folhas_do_material, material, roteiro_de_edicao
from servidor.conferencia_video import achar_ffmpeg
from tests.servidor.apoio import ClaudeFalso, cliente, montar, wav_mudo
from tests.servidor.test_dinamico_no_painel import criar_canal_dinamico
from tests.servidor.test_fila_e_roteiro import criar_canal, esperar, etapa
from tests.servidor.test_material import video_de_material


def gameplay(arquivo: Path, segundos=12):
    """Uma gravação de jogo de teste: 30 quadros por segundo e um quadro-chave a cada 2 s, como o OBS."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([achar_ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=640x360:d={segundos}:r=30",
                    "-g", "60", "-c:v", "libx264", "-preset", "ultrafast", str(arquivo)], check=True)


def com_material(c, tmp_path, canal) -> dict:
    video = video_de_material(c, tmp_path, canal)
    pasta = Path(video["pasta"]) / "material"
    wav_mudo(pasta / "audios" / "abertura.wav", segundos=3.0)
    Image.new("RGB", (1200, 800), "white").save(pasta / "fotos" / "coliseu.jpg")
    gameplay(pasta / "gravacoes" / "jogo.mp4")
    return video


def rodar_a_6m(c, video):
    c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
    c.post("/api/fila/retomar")
    esperar(c, video, 6, "concluida", limite=30)


def test_a_6m_do_dinamico_faz_as_folhas_da_gameplay_e_nao_refaz(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["falha"]))
    with cliente(app) as c:
        video = com_material(c, tmp_path, criar_canal_dinamico(c, tmp_path))
        rodar_a_6m(c, video)
        pasta = Path(video["pasta"]) / "material"
        folhas = sorted((pasta / folhas_do_material.PASTA).glob("*.jpg"))
        antes = [f.stat().st_mtime for f in folhas]
        rodar_a_6m(c, video)
        depois = [f.stat().st_mtime for f in sorted((pasta / folhas_do_material.PASTA).glob("*.jpg"))]

    indice = json.loads((pasta / folhas_do_material.PASTA / folhas_do_material.INDICE).read_text(encoding="utf-8"))
    do_jogo = indice["gravacoes/jogo.mp4"]
    assert len(folhas) == 1 and do_jogo["folhas"][0]["arquivo"] == f"{folhas_do_material.PASTA}/{folhas[0].name}"
    assert do_jogo["miniaturas"] == 6 and do_jogo["folhas"][0]["de"] == 0.0 and do_jogo["folhas"][0]["ate"] >= 10.0
    assert Image.open(folhas[0]).width >= 1200
    assert antes == depois  # rodar de novo não refaz o que não mudou


def test_os_outros_estilos_nao_ganham_folhas(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["falha"]))
    with cliente(app) as c:
        video = com_material(c, tmp_path, criar_canal(c, tmp_path))
        rodar_a_6m(c, video)

    assert not (Path(video["pasta"]) / "material" / folhas_do_material.PASTA).exists()


def test_a_decupagem_do_dinamico_ve_as_folhas_e_revisa_a_folha_da_edicao(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = com_material(c, tmp_path, criar_canal_dinamico(c, tmp_path))
        rodar_a_6m(c, video)
        esperar(c, video, 7, "esperando_aprovacao", limite=20)

    pedido, revisao = claude.chamadas[0].texto, claude.chamadas[1].texto
    assert "material/folhas/gravacoes--jogo.mp4--001.jpg" in pedido and "0:00 a 0:1" in pedido
    assert "folha da edição" in revisao and folhas_do_material.FOLHA_DA_EDICAO in revisao
    assert claude.chamadas[1].sessao == "sessao-decupagem"  # a revisão continua a conversa da decupagem
    assert (Path(video["pasta"]) / folhas_do_material.FOLHA_DA_EDICAO).is_file()


def test_a_decupagem_dos_outros_estilos_nao_revisa(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = com_material(c, tmp_path, criar_canal(c, tmp_path))
        rodar_a_6m(c, video)
        esperar(c, video, 7, "esperando_aprovacao", limite=20)

    assert len(claude.chamadas) == 1 and "material/folhas" not in claude.chamadas[0].texto


def test_a_folha_da_edicao_mostra_o_que_esta_na_tela_em_cada_trecho(tmp_path):
    pasta = tmp_path / "video"
    material.criar_pastas(pasta)
    wav_mudo(pasta / "material" / "audios" / "fala.wav", segundos=4.0)
    gameplay(pasta / "material" / "gravacoes" / "jogo.mp4")
    Image.new("RGB", (1200, 800), (200, 30, 30)).save(pasta / "material" / "fotos" / "vermelha.jpg")
    roteiro = roteiro_de_edicao.ler(json.dumps({"titulo": "T", "formato": "vertical", "trechos": [
        {"id": "T01", "arquivo": "audios/fala.wav", "inicio": 0, "fim": 2.0,
         "apoio": [{"arquivo": "gravacoes/jogo.mp4", "inicio": 5.0, "em": 0.0, "dur": 2.0, "layout": "tela-cheia"}]},
        {"id": "T02", "arquivo": "fotos/vermelha.jpg", "dur": 1.5},
        {"id": "T03", "arquivo": "audios/fala.wav", "inicio": 2.0, "fim": 4.0}]}))

    folha = folhas_do_material.folha_da_edicao(pasta, roteiro)

    im = Image.open(folha).convert("RGB")
    assert folha == pasta / folhas_do_material.FOLHA_DA_EDICAO and im.width >= 960
    vermelho = im.crop((folhas_do_material.CELULA[0] + 40, 40, 2 * folhas_do_material.CELULA[0] - 40, 120)).resize((1, 1))
    assert vermelho.getpixel((0, 0))[0] > 150  # a segunda miniatura é a foto do T02
