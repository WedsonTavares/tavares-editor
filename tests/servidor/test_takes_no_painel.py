"""Tarefa 100c, o 3.0: os takes do vídeo longo como vídeos filhos. Pedidos do Wedson (13/11): "fiz o bloco um e vejo se
fica bom, parecido com a aprovação aqui de cada etapa"; "bloco um sem defeitos avança pro 2, pode chamar de take 1".
Aprovar o roteiro do longo cria os takes (só o Take 1 começa); aprovar o vídeo do take libera o seguinte, na câmera em
que ele parou; o último libera a junção do vídeo longo. O take não leva música, pacote nem métricas."""
import json
from pathlib import Path

from servidor import takes
from servidor.banco import Banco
from servidor.etapas import Etapas
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, esperar, rodar_roteiro


def ate_os_takes(c, tmp_path):
    canal = criar_canal(c, tmp_path)
    longo = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Bolívia", "formato": "longo"}).json()
    rodar_roteiro(c, longo)
    roteiro = esperar(c, longo, 6, "esperando_aprovacao", limite=15)
    r = c.post(f"/api/etapas/{roteiro['id']}/aprovar")
    assert r.status_code == 200, r.text
    lista = c.get(f"/api/canais/{canal['id']}/videos").json()
    return canal, longo, [v for v in lista if v.get("relacao") == "take"]


def etapas_de(c, video):
    return {e["numero"]: e for e in c.get(f"/api/videos/{video['id']}/etapas").json()}


def painel(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["roteiro_longo"]))
    return app


def test_aprovar_o_roteiro_longo_cria_os_takes_e_so_o_take_1_comeca(tmp_path):
    with cliente(painel(tmp_path)) as c:
        _canal, longo, filhos = ate_os_takes(c, tmp_path)
        do_longo, take1, take2 = etapas_de(c, longo), etapas_de(c, filhos[0]), etapas_de(c, filhos[1])

    assert [(f["variante"], f["numero"]) for f in filhos] == [("1", longo["numero"]), ("2", longo["numero"]),
                                                               ("3", longo["numero"]), ("4", longo["numero"])]
    assert all(Path(f["pasta"]) == Path(longo["pasta"]) / "takes" / f"{int(f['variante']):02d}" for f in filhos)
    texto = (Path(filhos[1]["pasta"]) / "roteiro.md").read_text(encoding="utf-8")
    assert "fala 0 do capítulo 4" in texto and "capítulo 1," not in texto  # só as falas do take 2
    assert "## Notas do take (capítulos)" in texto and "Capítulo 4: Nome do capítulo 4" in texto
    assert take1[6]["estado"] == "concluida" and take1[7]["estado"] != "bloqueada"  # o Take 1 começa
    assert take2[6]["estado"] == "concluida" and take2[7]["estado"] == "bloqueada"  # o Take 2 espera
    assert do_longo[7]["estado"] == do_longo[8]["estado"] == "concluida" and do_longo[9]["estado"] == "bloqueada"
    assert do_longo[7]["mensagem"] == takes.FEITO_NOS_TAKES
    do_take = [takes.do_projeto(Path(f["pasta"])) for f in filhos]  # tarefa 100d: o que o quadro-chave do take recebe
    assert [c["numero"] for c in do_take[1]["capitulos"]] == [4, 5, 6] and do_take[1]["capitulos"][0]["titulo"] == "Nome do capítulo 4"
    assert [d["fim_limpo"] for d in do_take] == [True, True, True, False] and do_take[3]["de"] == 4


def takes_parados(c, tmp_path, filhos):
    """Espera o quadro-chave do Take 1 (que começa sozinho) terminar e dá por feitos o quadro-chave, a narração e a
    montagem de todos os takes, para nada rodar em segundo plano enquanto o teste aprova."""
    import time
    fim = time.monotonic() + 15
    while etapas_de(c, filhos[0])[7]["estado"] in ("pronta", "na_fila", "rodando") and time.monotonic() < fim:
        time.sleep(0.05)
    with Banco(tmp_path / "dados").conexao() as con:
        for f in filhos:
            con.execute("UPDATE etapa SET estado = 'concluida' WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero"
                        " BETWEEN 7 AND 9", (f["id"],))


def aprovar_o_take(c, tmp_path, take, camera_final):
    """Põe o take com o vídeo final pronto e o "Ajustes e vídeo final" esperando aprovação, e aprova."""
    pasta = Path(take["pasta"])
    (pasta / "projeto.json").write_text(json.dumps({"arquivo_saida": "t.mp4", "cenas": [
        {"id": "S01", "texto": "a", "camera": [-64.8, -17.0, 1.2]}, {"id": "S02", "texto": "b", "camera": camera_final}]}),
        encoding="utf-8")
    (pasta / "t.mp4").write_bytes(b"mp4")
    with Banco(tmp_path / "dados").conexao() as con:
        con.execute("UPDATE etapa SET estado = 'esperando_aprovacao' WHERE alvo_tipo = 'video' AND alvo_id = ? AND numero = 10",
                    (take["id"],))
    etapa = etapas_de(c, take)[10]
    r = c.post(f"/api/etapas/{etapa['id']}/aprovar")
    assert r.status_code == 200, r.text


def test_o_take_aprovado_libera_o_seguinte_na_camera_em_que_parou(tmp_path):
    with cliente(painel(tmp_path)) as c:
        _canal, _longo, filhos = ate_os_takes(c, tmp_path)
        aprovar_o_take(c, tmp_path, filhos[0], [-68.5, -21.5, 2.2])
        take1, take2 = etapas_de(c, filhos[0]), etapas_de(c, filhos[1])

    assert take1[10]["estado"] == "concluida"
    assert take1[11]["estado"] == take1[12]["estado"] == "concluida"  # o take não tem pacote nem métricas
    assert take2[7]["estado"] != "bloqueada"  # o Take 2 começa
    camera = json.loads((Path(filhos[1]["pasta"]) / takes.CAMERA_INICIAL).read_text(encoding="utf-8"))
    assert camera == {"camera": [-68.5, -21.5, 2.2]}


def test_com_todos_os_takes_aprovados_a_juncao_do_video_longo_comeca(tmp_path):
    with cliente(painel(tmp_path)) as c:
        _canal, longo, filhos = ate_os_takes(c, tmp_path)
        takes_parados(c, tmp_path, filhos)
        aprovar_o_take(c, tmp_path, filhos[3], [-70.4, -23.6, 3.0])
        antes = etapas_de(c, longo)[9]["estado"]
        for f in filhos[:3]:
            aprovar_o_take(c, tmp_path, f, [-68.5, -21.5, 2.2])
        do_longo = etapas_de(c, longo)

    assert antes == "bloqueada"  # faltam os Takes 1 a 3 (tarefa 100e: a junção espera todos)
    assert do_longo[9]["estado"] != "bloqueada"


def test_o_take_nao_leva_a_musica_do_canal(tmp_path):
    canal = tmp_path / "canal"
    (canal / "musica").mkdir(parents=True)
    (canal / "musica" / "faixa.mp3").write_bytes(b"mp3")
    pasta = tmp_path / "take"
    pasta.mkdir()
    registros = []

    Etapas._trazer_musica_do_canal(pasta, {"relacao": "take", "canal_pasta": str(canal), "numero": 1}, registros.append)
    assert not (pasta / "musica").exists() and "sem música" in registros[0]
    Etapas._trazer_musica_do_canal(pasta, {"relacao": None, "canal_pasta": str(canal), "numero": 1}, registros.append)
    assert (pasta / "musica" / "faixa.mp3").exists()  # o vídeo de sempre leva a música, como antes
