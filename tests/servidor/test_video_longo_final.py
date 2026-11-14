"""Tarefa 100e, o 3.0: o vídeo longo, o pai dos takes. Pedido do Wedson (13/11): "n pode parecer junção, no fim deve
ficar liso liso". Com todos os takes aprovados, a montagem junta os takes (juntar.py) com a música do canal contínua; o
"Ajustes e vídeo final" confere o vídeo inteiro e mostra a emenda que aparece; o ajuste é pedido no take; o pacote
leva a capa deitada (16:9) e os capítulos com os tempos medidos na junção. O take não entra no placar."""
import json
from pathlib import Path

from PIL import Image

from servidor import takes
from servidor.banco import Banco
from servidor.etapas import Etapas, nome_do_mp4
from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar, roteiro_longo
from tests.servidor.test_fila_e_roteiro import criar_canal, esperar
from tests.servidor.test_takes_no_painel import aprovar_o_take, ate_os_takes, etapas_de, takes_parados

CAMERAS = ([-68.5, -21.5, 2.2], [-66.0, -19.0, 2.0], [-64.8, -17.0, 1.5], [-70.4, -23.6, 3.0])


def painel(tmp_path, motor=None, cenarios=("roteiro_longo", "falha")):
    motor, conferente = motor or MotorFalso(), ConferenteFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=list(cenarios)), motores=motor, conferente=conferente)
    return app, motor, conferente


def no_banco(tmp_path, sql, *args):
    with Banco(tmp_path / "dados").conexao() as con:
        con.execute(sql, args)


def aprovar_todos(c, tmp_path, filhos):
    """Os takes aprovados em ordem, com o quadro-chave, a narração e a montagem de cada um já feitos."""
    takes_parados(c, tmp_path, filhos)
    for f, camera in zip(filhos, CAMERAS):
        aprovar_o_take(c, tmp_path, f, camera)


def com_musica(canal):
    (Path(canal["pasta"]) / "musica").mkdir(parents=True, exist_ok=True)
    (Path(canal["pasta"]) / "musica" / "faixa.mp3").write_bytes(b"mp3")


def test_aprovado_o_ultimo_take_o_painel_junta_tudo_com_a_musica_e_confere_o_video_inteiro(tmp_path):
    app, motor, conferente = painel(tmp_path)
    with cliente(app) as c:
        canal, longo, filhos = ate_os_takes(c, tmp_path)
        com_musica(canal)
        aprovar_todos(c, tmp_path, filhos)
        final = esperar(c, longo, 10, "esperando_aprovacao", limite=15)
        do_longo = etapas_de(c, longo)
        video = c.get(f"/api/videos/{longo['id']}/video")

    pasta = Path(longo["pasta"])
    juncoes = [ch for ch in motor.chamadas if ch[0] == "juntar"]
    assert juncoes == [("juntar", pasta, ["--saida", nome_do_mp4(longo)])]
    assert (pasta / "musica" / "faixa.mp3").exists()  # a música do canal entra uma vez, na junção
    assert do_longo[9]["estado"] == "concluida"
    arquivo, formato, duracao, _log, fps = conferente.chamadas[-1]
    assert (arquivo, formato, duracao, fps) == (pasta / nome_do_mp4(longo), "longo", 720.5, 30)
    assert "APARECE" not in (final["mensagem"] or "")
    assert video.status_code == 200


def test_a_emenda_que_aparece_vai_para_o_wedson_ver_no_ponto_certo(tmp_path):
    app, motor, _conferente = painel(tmp_path, MotorFalso(emenda_aparece=True))
    with cliente(app) as c:
        _canal, longo, filhos = ate_os_takes(c, tmp_path)
        aprovar_todos(c, tmp_path, filhos)
        final = esperar(c, longo, 10, "esperando_aprovacao", limite=15)

    assert "emenda" in final["mensagem"] and "03:00" in final["mensagem"]
    assert "Take 1 e o Take 2" in final["mensagem"]


def test_a_juncao_espera_todos_os_takes_aprovados(tmp_path):
    app, motor, _conferente = painel(tmp_path)
    with cliente(app) as c:
        _canal, longo, filhos = ate_os_takes(c, tmp_path)
        takes_parados(c, tmp_path, filhos)
        for f, camera in zip(filhos[:2], CAMERAS):
            aprovar_o_take(c, tmp_path, f, camera)
        no_banco(tmp_path, "UPDATE etapa SET estado = 'pronta' WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero = 9",
                 longo["id"])
        c.post(f"/api/etapas/{etapas_de(c, longo)[9]['id']}/rodar")
        c.post("/api/fila/retomar")
        falhou = esperar(c, longo, 9, "falhou", limite=15)

    assert "Take 3" in falhou["mensagem"] and "Take 4" in falhou["mensagem"]
    assert not [ch for ch in motor.chamadas if ch[0] == "juntar"]


def test_o_ajuste_pedido_no_video_inteiro_e_feito_no_take(tmp_path):
    app, _motor, _conferente = painel(tmp_path)
    with cliente(app) as c:
        _canal, longo, filhos = ate_os_takes(c, tmp_path)
        aprovar_todos(c, tmp_path, filhos)
        final = esperar(c, longo, 10, "esperando_aprovacao", limite=15)
        r = c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "No minuto 7 o mapa some."})
        assert r.status_code == 200, r.text
        de_novo = esperar(c, longo, 10, "esperando_aprovacao", limite=15)

    assert "no take" in de_novo["mensagem"] and "Take 3" in de_novo["mensagem"]
    assert not de_novo.get("comentario")


def test_o_take_aprovado_de_novo_junta_outra_vez_sem_refazer_o_take_seguinte(tmp_path):
    app, motor, _conferente = painel(tmp_path)
    with cliente(app) as c:
        _canal, longo, filhos = ate_os_takes(c, tmp_path)
        aprovar_todos(c, tmp_path, filhos)
        esperar(c, longo, 10, "esperando_aprovacao", limite=15)
        aprovar_o_take(c, tmp_path, filhos[1], [-66.5, -19.5, 2.0])  # o Take 2, depois de um ajuste
        esperar(c, longo, 10, "esperando_aprovacao", limite=15)
        take3 = etapas_de(c, filhos[2])

    assert len([ch for ch in motor.chamadas if ch[0] == "juntar"]) == 2
    assert take3[7]["estado"] == "concluida"  # o Take 3 não roda de novo sozinho
    camera = json.loads((Path(filhos[2]["pasta"]) / takes.CAMERA_INICIAL).read_text(encoding="utf-8"))
    assert camera == {"camera": [-66.5, -19.5, 2.0]}  # fica anotada para o próximo ajuste do Take 3


def test_o_take_nao_entra_no_placar_do_canal(tmp_path):
    app, _motor, _conferente = painel(tmp_path)
    with cliente(app) as c:
        canal, longo, _filhos = ate_os_takes(c, tmp_path)
        placar = c.get(f"/api/canais/{canal['id']}/placar").json()

    assert [v["numero"] for v in placar["videos"]] == [longo["numero"]]


def test_o_pedido_da_capa_do_longo_escolhe_o_take_e_a_cena(tmp_path):
    longo = Etapas._pedido_da_capa({"estilo": "mapa", "formato": "longo", "relacao": None}, False)
    short = Etapas._pedido_da_capa({"estilo": "mapa", "formato": "vertical", "relacao": None}, False)

    assert '"T2:S05"' in longo and "takes/02/projeto.json" in longo and "16:9" in longo
    assert "T2:S05" not in short


def test_a_capa_do_longo_sai_da_cena_do_take(tmp_path):
    pasta = tmp_path / "longo"
    for n in (1, 2):
        (pasta / "takes" / f"{n:02d}").mkdir(parents=True)
        (pasta / "takes" / f"{n:02d}" / "projeto.json").write_text("{}", encoding="utf-8")
    short = tmp_path / "short"
    short.mkdir()
    (short / "projeto.json").write_text("{}", encoding="utf-8")

    assert takes.onde_da_capa(pasta, "T2:S05") == (pasta / "takes" / "02", "S05")
    assert takes.onde_da_capa(pasta, "2:S03") == (pasta / "takes" / "02", "S03")
    assert takes.onde_da_capa(pasta, "S04") == (pasta / "takes" / "01", "S04")
    assert takes.onde_da_capa(short, "S02") == (short, "S02")  # o Short continua como está


def test_os_capitulos_da_descricao_sao_os_medidos_na_juncao(tmp_path):
    (tmp_path / takes.JUNCAO).write_text(json.dumps({"capitulos": [
        {"segundos": 0.0, "tempo": "00:00", "titulo": "A noite do porto"},
        {"segundos": 61.4, "tempo": "01:01", "titulo": "O salitre"}], "avisos": []}, ensure_ascii=False), encoding="utf-8")

    texto = takes.capitulos_para_a_descricao(tmp_path)

    assert texto == "00:00 A noite do porto\n01:01 O salitre"
    assert takes.capitulos_para_a_descricao(tmp_path / "sem") == ""


def test_o_pacote_do_longo_leva_os_capitulos_e_a_capa_deitada(tmp_path):
    motor = MotorFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["pacote_seo"]), motores=motor, conferente=ConferenteFalso())
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        longo = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Bolívia", "formato": "longo"}).json()
        pasta = Path(longo["pasta"])
        (pasta / "roteiro.md").write_text(roteiro_longo(), encoding="utf-8")
        for n in (1, 2):
            d = pasta / "takes" / f"{n:02d}"
            d.mkdir(parents=True)
            (d / "projeto.json").write_text(json.dumps({"titulo": "t", "tema": "atlas2", "arquivo_saida": "t.mp4",
                                                        "cenas": [{"id": "S01", "texto": "a"}]}), encoding="utf-8")
        (pasta / nome_do_mp4(longo)).write_bytes(b"mp4")
        (pasta / takes.JUNCAO).write_text(json.dumps({"capitulos": [
            {"segundos": 0.0, "tempo": "00:00", "titulo": "A noite do porto"},
            {"segundos": 61.4, "tempo": "01:01", "titulo": "O salitre"}], "avisos": []}, ensure_ascii=False),
            encoding="utf-8")
        no_banco(tmp_path, "UPDATE etapa SET estado = 'concluida' WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero < 11",
                 longo["id"])
        no_banco(tmp_path, "UPDATE etapa SET estado = 'pronta' WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero = 11",
                 longo["id"])
        r = c.post(f"/api/etapas/{etapas_de(c, longo)[11]['id']}/rodar")
        assert r.status_code == 200, r.text
        c.post("/api/fila/retomar")
        esperar(c, longo, 11, "concluida", limite=15)
        pedido = next(p.texto for p in app.state.claude_falso.chamadas if "Formato Longo" in p.texto)

    assert "00:00 A noite do porto" in pedido and "01:01 O salitre" in pedido
    assert "Mapa: NASA" in pedido  # o Atlas 2.0 dos takes pede o crédito do mapa
    assert Image.open(pasta / "capa.jpg").size == (1280, 720)
    assert any(ch[1] == pasta / "takes" / "01" and "--capa" in ch[2] for ch in motor.chamadas)
