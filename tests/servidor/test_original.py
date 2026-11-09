"""Tarefa 28: o roteiro conta a mesma história do vídeo original do canal modelo (pedido do Wedson em 08/11:
"a história deve ser a mesma, mesmo que com outras palavras e tradução; visualmente pode ser mais flexível")."""
import os
import time
from pathlib import Path

import pytest

from servidor.original import texto_da_legenda
from tests.servidor.apoio import ClaudeFalso, YtdlpFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_video, esperar
from tests.servidor.test_pautas import canal_com_pautas


so_no_linux = pytest.mark.skipif(os.name == "nt", reason="usa um programa de mentira em script com shebang (só no Linux)")


def criar_da_pauta(c, canal, numero=2) -> dict:
    r = c.post(f"/api/canais/{canal['id']}/videos", json={"pauta": numero, "comecar": True})
    assert r.status_code == 201, r.text
    c.post("/api/fila/retomar")
    return r.json()


def test_a_legenda_automatica_vira_texto_corrido_sem_repeticao():
    from tests.servidor.apoio import LEGENDA_DO_ORIGINAL
    assert texto_da_legenda(LEGENDA_DO_ORIGINAL) == (
        "How did Rome turn two lakes into a navy base?\nIn 37 BC, Sextus Pompey & his fleet cut Rome's grain.")


def test_as_falas_da_legenda_com_o_tempo_de_cada_uma():
    """Tarefa 35: um quadro do vídeo original por fala; a legenda automática repete a linha anterior ao rolar."""
    from servidor.original import falas_com_tempo
    from tests.servidor.apoio import LEGENDA_DO_ORIGINAL

    assert falas_com_tempo(LEGENDA_DO_ORIGINAL) == [
        (0.0, 2.0, "How did Rome"), (2.01, 4.0, "turn two lakes into a navy base?"),
        (4.0, 6.0, "In 37 BC, Sextus Pompey & his fleet cut Rome's grain.")]


def test_o_roteiro_e_o_quadro_chave_veem_o_video_original_quadro_a_quadro(tmp_path):
    """Decisão do Wedson em 09/11: a IA pode acessar o vídeo original. O painel baixa o vídeo em resolução baixa e tira
    um quadro por fala, em folhas com o tempo e a frase; o roteiro e o quadro-chave mandam olhar."""
    from PIL import Image
    claude, ytdlp = ClaudeFalso(cenarios=["escreve", "projeto"]), YtdlpFalso()
    app, *_ = montar(tmp_path, claude=claude, ytdlp=ytdlp)
    with cliente(app) as c:
        video = criar_da_pauta(c, canal_com_pautas(c, tmp_path))
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, video, 7, "esperando_aprovacao")

    pasta = Path(video["pasta"])
    folha = pasta / "original" / "folha_01.jpg"
    assert folha.exists() and Image.open(folha).width > 500
    assert ytdlp.videos_baixados == ["https://www.youtube.com/shorts/l4gos000001"]
    assert "original/folha_01.jpg" in (pasta / "original.md").read_text(encoding="utf-8")
    assert "original/folha" in claude.chamadas[0].texto  # o roteiro: o ritmo
    assert "original/folha_01.jpg" in claude.chamadas[1].texto  # o quadro-chave: o que aparece em cada momento


def test_sem_conseguir_baixar_o_video_original_o_roteiro_segue_com_a_legenda(tmp_path):
    claude, ytdlp = ClaudeFalso(cenarios=["escreve"]), YtdlpFalso(falha_no_video=True)
    app, *_ = montar(tmp_path, claude=claude, ytdlp=ytdlp)
    with cliente(app) as c:
        video = criar_da_pauta(c, canal_com_pautas(c, tmp_path))

        esperar(c, video, 6, "esperando_aprovacao")

    pasta = Path(video["pasta"])
    assert (pasta / "original.md").exists() and not (pasta / "original" / "folha_01.jpg").exists()


def test_o_cabecalho_do_youtube_fica_fora_e_fala_so_de_numero_fica():
    vtt = ("WEBVTT\nKind: captions\nLanguage: en\n\nStyle:\n::cue(c.colorCCCCCC) { color: rgb(204,204,204); }\n##\n\n"
           "1\n00:00:00.000 --> 00:00:01.000\nThey&nbsp;needed\n\n2\n00:00:01.000 --> 00:00:02.000\n300\n\n"
           "00:00:02.000 --> 00:00:03.000\n[Music] ships.\n")
    assert texto_da_legenda(vtt) == "They needed 300 ships."


def test_o_roteiro_da_pauta_busca_o_original_e_segue_a_mesma_historia(tmp_path):
    claude, ytdlp = ClaudeFalso(cenarios=["escreve"]), YtdlpFalso()
    app, *_ = montar(tmp_path, claude=claude, ytdlp=ytdlp)
    with cliente(app) as c:
        video = criar_da_pauta(c, canal_com_pautas(c, tmp_path))
        esperar(c, video, 6, "esperando_aprovacao")
        original = c.get(f"/api/videos/{video['id']}/original")

    arq = (Path(video["pasta"]) / "original.md").read_text(encoding="utf-8")
    assert "youtube.com/shorts/l4gos000001" in arq and "Sextus Pompey" in arq and "457" in arq
    assert ytdlp.chamadas[0] == "https://www.youtube.com/@MapExtraa/shorts"
    pedido = claude.chamadas[0].texto
    assert "original.md" in pedido and "mesma história" in pedido
    assert original.status_code == 200 and "Sextus Pompey" in original.text


def test_sem_achar_o_original_o_roteiro_segue_so_com_a_pauta(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude, ytdlp=YtdlpFalso(aba_do_modelo=[]))
    with cliente(app) as c:
        video = criar_da_pauta(c, canal_com_pautas(c, tmp_path))
        esperar(c, video, 6, "esperando_aprovacao")
        original = c.get(f"/api/videos/{video['id']}/original")

    assert not (Path(video["pasta"]) / "original.md").exists()
    assert "mesma história" not in claude.chamadas[0].texto
    assert "Não achei o original" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")
    assert original.status_code == 404


def test_com_o_yt_dlp_falhando_o_roteiro_nao_falha(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]), ytdlp=YtdlpFalso(falha=True))
    with cliente(app) as c:
        video = criar_da_pauta(c, canal_com_pautas(c, tmp_path))
        esperar(c, video, 6, "esperando_aprovacao")

    assert "atualize o yt-dlp" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_acha_o_titulo_igual_antes_do_parecido_e_nao_chuta_entre_parecidos(tmp_path):
    parte_2 = {"id": "p4rte200001", "title": "How did Rome turn two lakes into a navy base? Part 2", "view_count": 9000}
    igual = {"id": "l4gos000001", "title": "How did Rome turn two lakes into a navy base?", "view_count": 457000}
    parte_3 = {"id": "p4rte300001", "title": "How did Rome turn two lakes into a navy base? Part 3", "view_count": 8000}
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]), ytdlp=YtdlpFalso(aba_do_modelo=[parte_2, igual]))
    with cliente(app) as c:
        certo = criar_da_pauta(c, canal_com_pautas(c, tmp_path))
        esperar(c, certo, 6, "esperando_aprovacao")
    assert "l4gos000001" in (Path(certo["pasta"]) / "original.md").read_text(encoding="utf-8")

    app, *_ = montar(tmp_path / "b", claude=ClaudeFalso(cenarios=["escreve"]), ytdlp=YtdlpFalso(aba_do_modelo=[parte_2, parte_3]))
    with cliente(app) as c:
        duvida = criar_da_pauta(c, canal_com_pautas(c, tmp_path / "b"))
        esperar(c, duvida, 6, "esperando_aprovacao")
    assert not (Path(duvida["pasta"]) / "original.md").exists()
    assert "mais de um vídeo" in (Path(duvida["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_pedir_correcao_no_roteiro_leva_a_regra_da_mesma_historia_junto(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_da_pauta(c, canal_com_pautas(c, tmp_path))
        roteiro = esperar(c, video, 6, "esperando_aprovacao")
        c.post(f"/api/videos/{video['id']}/conversa", json={"texto": "Siga a ordem do original com mais rigor.", "etapa_id": roteiro["id"]})
        fim = time.monotonic() + 5
        while len(claude.chamadas) < 2 and time.monotonic() < fim:
            time.sleep(0.05)

    refeito = claude.chamadas[1].texto
    assert "mesma história" in refeito and "Siga a ordem do original com mais rigor." in refeito


def test_video_de_titulo_livre_nao_procura_original(tmp_path):
    ytdlp = YtdlpFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]), ytdlp=ytdlp)
    with cliente(app) as c:
        canal = canal_com_pautas(c, tmp_path)
        video = criar_video(c, canal, titulo="Outro assunto")
        c.post(f"/api/etapas/{[e for e in c.get(f'/api/videos/{video['id']}/etapas').json() if e['numero'] == 6][0]['id']}/rodar")
        c.post("/api/fila/retomar")
        esperar(c, video, 6, "esperando_aprovacao")

    assert ytdlp.chamadas == []


YTDLP_DE_MENTIRA = """#!/usr/bin/env python3
import json, sys
from pathlib import Path
args = sys.argv[1:]
Path({registro!r}).write_text(json.dumps(args))
if "--skip-download" in args:
    modelo = args[args.index("-o") + 1]
    Path(modelo.replace("%(id)s", "l4gos000001").replace("%(ext)s", "en.vtt")).write_text({vtt!r})
else:
    print(json.dumps({{"entries": [{{"id": "l4gos000001", "title": "How did Rome turn two lakes into a navy base?"}}]}}))
"""


@so_no_linux
def test_o_yt_dlp_de_verdade_pega_a_legenda_sem_baixar_o_video(tmp_path):
    import json
    import stat
    from servidor.ytdlp import YtdlpDeVerdade
    from tests.servidor.apoio import LEGENDA_DO_ORIGINAL
    registro, exe = tmp_path / "registro.json", tmp_path / "yt-dlp"
    exe.write_text(YTDLP_DE_MENTIRA.format(registro=str(registro), vtt=LEGENDA_DO_ORIGINAL), encoding="utf-8")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    ytdlp = YtdlpDeVerdade(executavel=str(exe))

    aba = ytdlp.json("https://www.youtube.com/@MapExtraa/shorts", 300)
    vtt = ytdlp.legenda("https://www.youtube.com/shorts/l4gos000001")

    args = json.loads(registro.read_text())
    assert aba["entries"][0]["id"] == "l4gos000001"
    assert vtt == LEGENDA_DO_ORIGINAL
    assert "--skip-download" in args and "--write-auto-subs" in args and args[-1].endswith("l4gos000001")


@so_no_linux
def test_legenda_que_chegou_vale_mesmo_com_o_yt_dlp_saindo_com_erro(tmp_path):
    import stat
    from servidor.ytdlp import YtdlpDeVerdade
    from tests.servidor.apoio import LEGENDA_DO_ORIGINAL
    exe = tmp_path / "yt-dlp"
    exe.write_text(YTDLP_DE_MENTIRA.format(registro=str(tmp_path / "r.json"), vtt=LEGENDA_DO_ORIGINAL)
                   + "print('ERROR: Unable to download video subtitles for pt: HTTP Error 429', file=sys.stderr)\nsys.exit(1)\n",
                   encoding="utf-8")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)

    assert YtdlpDeVerdade(executavel=str(exe)).legenda("https://www.youtube.com/watch?v=l4gos000001") == LEGENDA_DO_ORIGINAL


def test_com_o_painel_fechando_o_yt_dlp_nao_roda_mais(tmp_path):
    import pytest
    from servidor.ytdlp import YtdlpDeVerdade, YtdlpParado
    ytdlp = YtdlpDeVerdade(executavel=str(tmp_path / "nem-existe"))
    ytdlp.parar()
    with pytest.raises(YtdlpParado):
        ytdlp.json("https://www.youtube.com/@MapExtraa/shorts", 10)


def test_canal_so_de_shorts_sem_achar_nao_vira_erro_do_yt_dlp(tmp_path):
    """O Map Extra não tem aba de vídeos: lida a de Shorts sem o título, o motivo é "não está", não um erro do yt-dlp."""
    from servidor.original import achar
    from servidor.ytdlp import YtdlpFalhou

    class SoShorts(YtdlpFalso):
        def json(self, url, limite):
            if url.endswith("/videos"):
                raise YtdlpFalhou("ERROR: [youtube:tab] @MapExtraa: This channel does not have a videos tab")
            return super().json(url, limite)

    assert achar(SoShorts(), "@MapExtraa", "Um título que não existe no canal") is None


def test_as_opcoes_de_processo_do_windows_se_somam_sem_repetir(tmp_path):
    """No Windows, "grupo próprio" e "sem janela" mexem os dois em creationflags: repetidos, o Popen recusa
    ("got multiple values for keyword argument 'creationflags'"), e o roteiro do Short 02 caiu assim em 08/11."""
    from servidor.processos import juntar
    assert juntar({"creationflags": 0x200}, {"creationflags": 0x8000000}) == {"creationflags": 0x8000200}
    assert juntar({"start_new_session": True}, {}) == {"start_new_session": True}


def test_erro_inesperado_na_busca_do_original_nao_derruba_o_roteiro(tmp_path):
    class Quebrado(YtdlpFalso):
        def json(self, url, limite):
            raise TypeError("Popen() got multiple values for keyword argument 'creationflags'")

    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]), ytdlp=Quebrado())
    with cliente(app) as c:
        video = criar_da_pauta(c, canal_com_pautas(c, tmp_path))
        esperar(c, video, 6, "esperando_aprovacao")

    assert "creationflags" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")
