"""Ajustes e vídeo final: conferência do vídeo, pedido de ajuste com remontagem e a aprovação final."""
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar, etapa
from tests.servidor.test_narracao_e_montagem import ate_a_narracao, confirmar


def ate_o_video_final(c, tmp_path):
    video = ate_a_narracao(c, tmp_path)
    confirmar(c, video)
    return video


def painel(tmp_path, cenarios=("escreve", "projeto"), problemas=()):
    motor, conferente = MotorFalso(), ConferenteFalso(problemas=list(problemas))
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=list(cenarios)), motores=motor, conferente=conferente)
    return app, motor, conferente


def test_depois_da_montagem_o_video_e_conferido_e_espera_a_aprovacao_final(tmp_path):
    app, _, conferente = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)

        esperar(c, video, 10, "esperando_aprovacao")
        relatorio = c.get(f"/api/videos/{video['id']}/conferencia-video").json()
        assert relatorio["ok"] is True and conferente.chamadas[0][1] == "vertical"


def test_problema_na_conferencia_aparece_para_voce(tmp_path):
    app, *_ = painel(tmp_path, problemas=["Volume"])
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)

        parada = esperar(c, video, 10, "esperando_aprovacao")
        assert "Volume" in parada["mensagem"]
        assert c.get(f"/api/videos/{video['id']}/conferencia-video").json()["ok"] is False


def test_aprovar_o_video_final_libera_o_pacote(tmp_path):
    app, *_ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/aprovar")

        assert etapa(c, video, 10)["estado"] == "concluida"
        assert etapa(c, video, 11)["estado"] != "bloqueada"


def test_pedido_de_ajuste_renarra_so_o_que_mudou_e_remonta_guardando_a_versao(tmp_path):
    app, motor, _ = painel(tmp_path, cenarios=("escreve", "projeto", "ajuste"))
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        s01 = Path(video["pasta"]) / "audio" / "S01.wav"
        antes = s01.stat().st_mtime_ns
        narracoes = sum("--narracao" in a for (_, _, a) in motor.chamadas)

        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Troque 3 meses por noventa dias na S02."})

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert s01.stat().st_mtime_ns == antes
        assert sum("--narracao" in a for (_, _, a) in motor.chamadas) == narracoes + 1
        versoes = Path(video["pasta"]) / "versoes"
        assert list(versoes.rglob("S02.wav")) and list(versoes.rglob("*.mp4"))


def test_ajuste_so_visual_nao_mexe_na_narracao(tmp_path):
    app, motor, _ = painel(tmp_path, cenarios=("escreve", "projeto", "ajuste_visual"))
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        narracoes = sum("--narracao" in a for (_, _, a) in motor.chamadas)

        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Câmera mais perto no começo."})

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert sum("--narracao" in a for (_, _, a) in motor.chamadas) == narracoes


def test_player_pode_avancar_e_voltar(tmp_path):
    app, *_ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        esperar(c, video, 10, "esperando_aprovacao")

        r = c.get(f"/api/videos/{video['id']}/video", headers={"Range": "bytes=0-3"})

        assert r.status_code == 206 and len(r.content) == 4


def test_o_ajuste_feito_nao_se_repete_ao_refazer_a_etapa(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve", "projeto", "ajuste_visual"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/reprovar", json={"comentario": "Câmera mais perto."})
        final = esperar(c, video, 10, "esperando_aprovacao", limite=15)
        chamadas = len(claude.chamadas)

        c.post(f"/api/etapas/{final['id']}/refazer")

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert len(claude.chamadas) == chamadas  # "câmera mais perto" não fica duas vezes mais perto


def test_ajuste_que_falha_na_narracao_retoma_sem_pedir_de_novo_ao_claude(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve", "projeto", "ajuste"])
    motor = MotorFalso()
    app, *_ = montar(tmp_path, claude=claude, motores=motor, conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        motor.ok = False
        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Noventa dias na S02."})
        falhou = esperar(c, video, 10, "falhou", limite=15)
        chamadas = len(claude.chamadas)
        motor.ok = True

        c.post(f"/api/etapas/{falhou['id']}/rodar")

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert len(claude.chamadas) == chamadas
        pasta = Path(video["pasta"])
        assert (pasta / "audio" / "S02.wav").exists()
        assert list(pasta.glob("*.mp4")), "o vídeo foi remontado"


def test_parte_para_ouvir_no_meio_do_ajuste_remonta_quando_voce_aprova(tmp_path):
    motor = MotorFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto", "ajuste"]), motores=motor, conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        motor.leituras["S02"] = "palavras completamente diferentes daqui"
        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Noventa dias na S02."})
        parada = esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert "ouvido" in parada["mensagem"]
        pasta = Path(video["pasta"])
        assert not list(pasta.glob("*.mp4")), "ainda sem vídeo: a remontagem espera você ouvir"

        c.post(f"/api/etapas/{parada['id']}/aprovar")

        final = esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert "ouvido" not in (final["mensagem"] or "")
        assert list(pasta.glob("*.mp4"))
        assert etapa(c, video, 11)["estado"] == "bloqueada"  # o pacote só depois de você aprovar o vídeo de verdade


def test_ajuste_guarda_a_parte_inteira_e_o_seguinte_nao_renarra_o_que_ja_esta_certo(tmp_path):
    motor = MotorFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto", "ajuste", "ajuste_visual"]), motores=motor,
                     conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/reprovar", json={"comentario": "Noventa dias na S02."})
        final = esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert list((Path(video["pasta"]) / "versoes").rglob("S02.meta.json"))
        narracoes = sum("--narracao" in a for (_, _, a) in motor.chamadas)

        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Câmera mais perto no começo."})

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert sum("--narracao" in a for (_, _, a) in motor.chamadas) == narracoes


def test_queda_para_a_cpu_na_remontagem_do_ajuste_aparece_na_conferencia(tmp_path):
    motor = MotorFalso()
    conferente = ConferenteFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto", "ajuste_visual"]), motores=motor, conferente=conferente)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        motor.aviso_cpu = True
        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Câmera mais perto."})

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert "CPU" in conferente.chamadas[-1][3]


def test_ajuste_que_estraga_o_projeto_volta_ao_projeto_anterior(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto", "projeto_invalido"]), motores=MotorFalso(),
                     conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        pasta = Path(video["pasta"])
        antes = (pasta / "projeto.json").read_text(encoding="utf-8")
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao')['id']}/reprovar", json={"comentario": "Mude tudo."})

        esperar(c, video, 10, "falhou", limite=15)
        assert (pasta / "projeto.json").read_text(encoding="utf-8") == antes
        assert list((pasta / "versoes").rglob("projeto.json"))


def test_ajuste_que_repete_a_fala_avisa_mesmo_depois_da_parada_para_ouvir(tmp_path):
    """Revisão da tarefa 30: o aviso se perdia quando o ajuste parava para você ouvir uma parte. Aprovar roda a etapa
    de novo, já sem o pedido, e o vídeo final saía sem o aviso."""
    motor = MotorFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto", "ajuste_repetido"]), motores=motor,
                     conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        assert "duas vezes" not in (final["mensagem"] or "")
        motor.leituras["S02"] = "palavras completamente diferentes daqui"
        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Comece a S02 lembrando dos piratas."})
        parada = esperar(c, video, 10, "esperando_aprovacao", limite=15)
        assert "ouvido" in parada["mensagem"] and "duas vezes" in parada["mensagem"]

        c.post(f"/api/etapas/{parada['id']}/aprovar")

        final = esperar(c, video, 10, "esperando_aprovacao", limite=15)
    assert "Vídeo final conferido" in final["mensagem"] and "S01" in final["mensagem"] and "duas vezes" in final["mensagem"]


def test_a_conferencia_espera_os_quadros_por_segundo_do_projeto(tmp_path):
    """Tarefa 92: o vídeo de sempre é conferido a 30 qps (o Atlas 2.0, a 60, vem do projeto)."""
    app, _, conferente = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)

        esperar(c, video, 10, "esperando_aprovacao")
        assert conferente.chamadas[0][4] == 30
