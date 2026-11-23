"""Tarefa 122g (21/11, pedido do Wedson): "o quadro-chave tá aparecendo só 3 quadros, eu quero que apareça todos os
quadros que vai aparecer no vídeo e os que tiver estranho, que ele recomendar ali que tá com erro, ele marca qual que é".
A rota entrega os quadros da revisão do desenho (cada cena no meio e perto do fim), com os problemas de cada um; nos vídeos
de antes, que só têm as folhas, entrega as folhas e a lista dos problemas."""
import json
from pathlib import Path

from tests.servidor.apoio import cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video

JPG = b"\xff\xd8\xff\xe0" + b"0" * 64

QUADROS = [{"arquivo": "quadros/001_S01_001.4s.jpg", "cena": "S01", "t": 1.4, "marcado": False},
           {"arquivo": "quadros/002_S01_002.6s.jpg", "cena": "S01", "t": 2.6, "marcado": False},
           {"arquivo": "quadros/003_S02_004.4s.jpg", "cena": "S02", "t": 4.4, "marcado": True},
           {"arquivo": "quadros/004_S02_005.6s.jpg", "cena": "S02", "t": 5.6, "marcado": False},
           {"arquivo": "quadros/005_S03_008.1s.jpg", "cena": "S03", "t": 8.1, "marcado": False}]
LEGENDA = {"tipo": "legenda", "cena": "S02", "de": 4.3, "ate": 4.5, "instante": True,
           "texto": "a figurinha (S02) cobre a legenda."}
PARADO = {"tipo": "parado", "cena": "S01", "de": 2.0, "ate": 4.6, "instante": False,
          "texto": "De 2,0 s a 4,6 s nada novo entra."}
SO_TEXTO = {"tipo": "so_texto", "cena": "S03", "de": 7.0, "ate": 7.0, "instante": False, "texto": "a S03 fica só no texto."}
CURTIR = {"tipo": "fora_da_tela", "cena": "S03", "de": 9.0, "ate": 9.0, "instante": True, "texto": "o botão saiu da tela."}


def revisao(pasta: Path, relatorio: dict, arquivos=()):
    destino = pasta / "quadro-chave" / "revisao"
    (destino / "quadros").mkdir(parents=True, exist_ok=True)
    for nome in arquivos:
        (destino / nome).write_bytes(JPG)
    (destino / "relatorio.json").write_text(json.dumps(relatorio, ensure_ascii=False), encoding="utf-8")


def test_todos_os_quadros_vem_com_a_cena_o_segundo_e_os_problemas(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        revisao(Path(video["pasta"]), {"duracao": 9.0, "cenas": 3, "folhas": ["folha_01.jpg"], "quadros": QUADROS,
                                       "problemas": [PARADO, LEGENDA]}, [q["arquivo"] for q in QUADROS])

        r = c.get(f"/api/videos/{video['id']}/revisao").json()

        assert r["folhas"] is False
        assert [(q["cena"], q["segundo"]) for q in r["quadros"]] == [(q["cena"], q["t"]) for q in QUADROS]
        por_segundo = {q["segundo"]: q["problemas"] for q in r["quadros"]}
        assert por_segundo[4.4] == [PARADO["texto"], LEGENDA["texto"]]  # o trecho parado e o que a conferência marcou
        assert por_segundo[5.6] == []  # a mesma cena, mas o erro não aparece neste quadro (23/11, o vídeo 14)
        assert por_segundo[2.6] == [PARADO["texto"]] and por_segundo[1.4] == []  # só no trecho parado
        assert por_segundo[8.1] == []
        assert next(q for q in r["quadros"] if q["segundo"] == 4.4)["marcado"] is True
        assert [p["texto"] for p in r["problemas"]] == [PARADO["texto"], LEGENDA["texto"]]


def test_o_quadro_da_revisao_abre_na_tela(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        revisao(Path(video["pasta"]), {"folhas": [], "quadros": QUADROS, "problemas": []}, [q["arquivo"] for q in QUADROS])
        nome = c.get(f"/api/videos/{video['id']}/revisao").json()["quadros"][2]["nome"]

        r = c.get(f"/api/videos/{video['id']}/revisao/{nome}")

        assert r.status_code == 200 and r.content == JPG


def test_o_que_esta_fora_da_revisao_e_recusado(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        revisao(Path(video["pasta"]), {"folhas": [], "quadros": [], "problemas": []})
        (Path(video["pasta"]) / "segredo.jpg").write_bytes(JPG)

        for nome in ("..%2F..%2Fsegredo.jpg", "quadros%2F..%2F..%2F..%2Fsegredo.jpg", "relatorio.json", "nada.jpg"):
            assert c.get(f"/api/videos/{video['id']}/revisao/{nome}").status_code == 404, nome


def test_o_video_de_antes_mostra_as_folhas_e_a_lista_dos_problemas(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        revisao(Path(video["pasta"]), {"folhas": ["folha_01.jpg", "folha_02.jpg"], "problemas": [LEGENDA]},
                ["folha_01.jpg", "folha_02.jpg"])

        r = c.get(f"/api/videos/{video['id']}/revisao").json()

        assert r["folhas"] is True
        assert [q["nome"] for q in r["quadros"]] == ["folha_01.jpg", "folha_02.jpg"]
        assert [p["texto"] for p in r["problemas"]] == [LEGENDA["texto"]]


def test_so_fica_marcado_o_quadro_em_que_o_erro_aparece(tmp_path):
    """23/11, o vídeo 14 do Lupa no Mapa: um aviso de um instante (o botão saindo, aos 18,0 s) pintava de vermelho todos os
    quadros da cena. O Wedson: "não quero que os quadros que sejam certos cheguem com erros". O aviso da cena inteira (o "só
    texto") continua nos quadros dela, uma vez; o do instante que não cai em nenhum quadro fica só na lista."""
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        revisao(Path(video["pasta"]), {"folhas": [], "quadros": QUADROS, "problemas": [SO_TEXTO, dict(SO_TEXTO), CURTIR]},
                [q["arquivo"] for q in QUADROS])

        r = c.get(f"/api/videos/{video['id']}/revisao").json()

        por_segundo = {q["segundo"]: q for q in r["quadros"]}
        assert por_segundo[8.1]["problemas"] == [SO_TEXTO["texto"]] and por_segundo[8.1]["marcado"] is True
        assert [t for t, q in por_segundo.items() if q["marcado"]] == [4.4, 8.1]  # o de 4,4 s o próprio motor marcou
        assert CURTIR["texto"] in [p["texto"] for p in r["problemas"]]


def test_as_perguntas_da_ia_nao_chegam_na_tela(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        pergunta = {"cena": "S01", "de": 0.0, "ate": 15.0, "texto": "o Acre fica no mapa por 15 s."}
        revisao(Path(video["pasta"]), {"folhas": [], "quadros": QUADROS[:2], "problemas": [], "perguntas": [pergunta]},
                [q["arquivo"] for q in QUADROS[:2]])

        r = c.get(f"/api/videos/{video['id']}/revisao").json()

        assert r["problemas"] == [] and not any(q["marcado"] for q in r["quadros"])


def test_sem_revisao_a_lista_vem_vazia(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))

        r = c.get(f"/api/videos/{video['id']}/revisao").json()

        assert r == {"quadros": [], "folhas": False, "problemas": []}
