"""Tarefa 96: manter como está (13/11, o vídeo 05 do Lupa no Mapa). O Wedson pediu um ajuste ("final ficou cortado"), a
etapa parou com uma pergunta cujas duas opções mudavam o vídeo, e ele escreveu na Conversa "já tá tudo certo, não mexa
mais em nada". A Conversa não chega à etapa, e com pergunta pendente o Aprovar não vale: para destravar, ele respondeu, e
toda resposta roda a etapa de novo ("falei para não mexer [...] e rodou tudo de novo"). Agora, na etapa parada com
perguntas que já tem o resultado pronto, "Manter como está e aprovar" guarda as perguntas como descartadas e aprova sem
rodar nada; responder continua rodando a etapa, como sempre."""
import json
from pathlib import Path

from servidor import mensagens
from servidor.etapas import PEDIDOS
from tests.servidor.apoio import cliente
from tests.servidor.test_ajustes_e_video_final import ate_o_video_final, painel
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro
from tests.servidor.test_perguntas import pausar_na_pergunta


def renders(motor):
    """As montagens do vídeo (a prévia e a final); a capa do pacote não conta."""
    return sum(1 for (_, _, a) in motor.chamadas if "--capa" not in a and "--narracao" not in a)


def test_o_ajuste_parado_com_pergunta_fica_como_estava_e_e_aprovado(tmp_path):
    app, motor, _ = painel(tmp_path, cenarios=("escreve", "projeto", "pergunta"))
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")
        pasta = Path(video["pasta"])
        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "final ficou cortado"})
        parada = esperar(c, video, 10, "esperando_resposta", limite=15)
        assert parada["pode_manter"] is True
        assert c.get(f"/api/etapas/{parada['id']}/perguntas").json()["pode_manter"] is True
        montagens = renders(motor)

        r = c.post(f"/api/etapas/{parada['id']}/manter")

        assert r.status_code == 200, r.text
        assert etapa(c, video, 10)["estado"] == "concluida"
        assert etapa(c, video, 11)["estado"] != "bloqueada"  # o Pacote é liberado
        assert renders(motor) == montagens  # nada foi remontado
        assert not (pasta / "perguntas.json").exists()
        descartada = json.loads((pasta / "perguntas" / "rodada-01-descartada.json").read_text(encoding="utf-8"))
        assert [p["id"] for p in descartada["perguntas"]] == ["Q1", "Q2"]
        assert "manteve" in (pasta / "CONTEXTO.md").read_text(encoding="utf-8")
        assert any("Manter como está" in m["texto"] for m in mensagens.ler(pasta))


def test_sem_resultado_pronto_nao_da_para_manter(tmp_path):
    """No primeiro roteiro ainda não há o que manter: as perguntas precisam de resposta."""
    app, _ = pausar_na_pergunta(tmp_path)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        parada = esperar(c, video, 6, "esperando_resposta")

        assert parada["pode_manter"] is False
        r = c.post(f"/api/etapas/{parada['id']}/manter")

        assert r.status_code == 409 and "responda" in r.json()["detail"]
        assert etapa(c, video, 6)["estado"] == "esperando_resposta"
        assert (Path(video["pasta"]) / "perguntas.json").exists()


def test_so_a_etapa_parada_com_perguntas_pode_ser_mantida(tmp_path):
    app, *_ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao")

        r = c.post(f"/api/etapas/{final['id']}/manter")

        assert r.status_code == 409 and "perguntas" in r.json()["detail"]
        assert final["pode_manter"] is False


def test_a_conversa_indica_o_botao_quando_voce_diz_para_nao_mexer():
    pedido = (PEDIDOS / "conversa.md").read_text(encoding="utf-8")

    assert "Manter como está e aprovar" in pedido
