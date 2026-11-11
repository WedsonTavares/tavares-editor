"""Tarefa 23: o quadro-chave (8M) e a montagem (9M) do meu material, pelo motor de edição; depois, as etapas 10 a 12
sem diferença do jeito "pauta"."""
import json
from pathlib import Path

from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_decupagem import ate_a_decupagem
from tests.servidor.test_fila_e_roteiro import esperar, etapa


def ate_o_video_final(c, tmp_path) -> dict:
    """Material medido, decupagem e quadro-chave aprovados: a 9M monta e a 10 confere."""
    video = ate_a_decupagem(c, tmp_path)
    c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao', limite=15)['id']}/aprovar")
    c.post(f"/api/etapas/{esperar(c, video, 8, 'esperando_aprovacao', limite=15)['id']}/aprovar")
    return video


def test_o_quadro_chave_e_a_montagem_saem_pelo_motor_de_edicao(tmp_path):
    motor, conferente = MotorFalso(), ConferenteFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["decupagem"]), motores=motor, conferente=conferente)
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao', limite=15)['id']}/aprovar")
        quadro = esperar(c, video, 8, "esperando_aprovacao", limite=15)
        quadros = c.get(f"/api/videos/{video['id']}/quadros").json()["quadros"]
        c.post(f"/api/etapas/{quadro['id']}/aprovar")
        esperar(c, video, 9, "concluida", limite=15)
        final = esperar(c, video, 10, "esperando_aprovacao", limite=15)
        player = c.get(f"/api/videos/{video['id']}/video", headers={"Range": "bytes=0-3"})
        previa = c.get(f"/api/videos/{video['id']}/video", params={"previa": True})

    pasta = Path(video["pasta"])
    saida = json.loads((pasta / "roteiro-de-edicao.json").read_text(encoding="utf-8"))["arquivo_saida"]
    assert len(quadros) == 3 and [m for m, _p, _a in motor.chamadas] == ["edicao"] * 3
    assert [a for _m, _p, a in motor.chamadas] == [["--quadros", "10%,50%,90%"], ["--rapido"], []]  # prévia antes do final
    assert saida == f"{video['numero']:02d}_Minha_viagem_a_Roma.mp4"  # o nome do MP4 é do painel, como no outro jeito
    assert (pasta / saida).exists() and (pasta / "timeline_premiere.xml").exists()
    assert player.status_code == 206 and previa.status_code == 404  # tarefa 64: pronto o final, a prévia sai
    assert conferente.chamadas[-1][0] == pasta / saida and abs(conferente.chamadas[-1][2] - 4.5) < 0.01  # dura o que o roteiro diz
    assert "Vídeo final conferido" in (final["mensagem"] or "") or final["estado"] == "esperando_aprovacao"


def test_ajuste_no_video_final_muda_o_roteiro_e_remonta(tmp_path):
    motor = MotorFalso()
    claude = ClaudeFalso(cenarios=["decupagem", "decupagem_so_legenda", "pacote"])
    app, *_ = montar(tmp_path, claude=claude, motores=motor, conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        final = esperar(c, video, 10, "esperando_aprovacao", limite=15)
        montagens = len(motor.chamadas)

        c.post(f"/api/etapas/{final['id']}/reprovar", json={"comentario": "Legenda verde, uma palavra por vez."})

        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        c.post(f"/api/etapas/{final['id']}/aprovar")
        assert etapa(c, video, 11)["estado"] != "bloqueada"  # o pacote, como no outro jeito

    pasta = Path(video["pasta"])
    pedido = next(ch.texto for ch in claude.chamadas if "assistiu ao vídeo final" in ch.texto)
    assert "Legenda verde, uma palavra por vez." in pedido and "Mude só o que" in pedido
    roteiro = json.loads((pasta / "roteiro-de-edicao.json").read_text(encoding="utf-8"))
    assert roteiro["legenda"]["destaque"] == "#22CC55"
    assert motor.chamadas[montagens:] == [("edicao", pasta, ["--rapido"]), ("edicao", pasta, [])]  # prévia e final de novo
    assert list((pasta / "versoes").rglob("*.mp4")) and list((pasta / "versoes").rglob("roteiro-de-edicao.json"))


def test_o_pacote_do_material_usa_a_fala_dos_trechos(tmp_path):
    claude = ClaudeFalso(cenarios=["decupagem", "pacote"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 10, 'esperando_aprovacao', limite=15)['id']}/aprovar")
        esperar(c, video, 11, "concluida", limite=15)

    pedido = claude.chamadas[-1].texto
    assert "Cheguei em Roma hoje." in pedido and "(sem roteiro)" not in pedido


def test_a_barra_da_fila_recebe_o_andamento_do_motor_de_edicao():
    """O motor de edição conta em "trechos" (o mapa conta em "quadros" e o documentário em "cenas")."""
    from servidor.etapas import Etapas
    etapas, recebidos = Etapas.__new__(Etapas), []
    etapas._progresso = recebidos.append

    etapas._ao_motor(lambda _texto: None)({"fase": "trechos", "feito": 1, "total": 4})

    assert recebidos == [{"fase": "trechos", "feito": 1, "total": 4}]


def test_montagem_interrompida_continua_pelo_final_sem_refazer_a_previa(tmp_path):
    motor = MotorFalso(falhar_no_final=1)
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["decupagem"]), motores=motor, conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        caiu = esperar(c, video, 9, "falhou", limite=15)
        antes = len(motor.chamadas)

        c.post(f"/api/etapas/{caiu['id']}/rodar")

        esperar(c, video, 9, "concluida", limite=15)
    pasta = Path(video["pasta"])
    assert motor.chamadas[antes:] == [("edicao", pasta, [])]  # a prévia desta montagem ficou; só o final rodou de novo
    assert not (pasta / "versoes").exists() or not list((pasta / "versoes").rglob("*_rapido.mp4"))


def test_quadro_chave_reprovado_com_pedido_muda_o_roteiro_e_redesenha(tmp_path):
    motor = MotorFalso()
    claude = ClaudeFalso(cenarios=["decupagem", "decupagem_so_legenda"])
    app, *_ = montar(tmp_path, claude=claude, motores=motor, conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_a_decupagem(c, tmp_path)
        c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao', limite=15)['id']}/aprovar")
        quadro = esperar(c, video, 8, "esperando_aprovacao", limite=15)
        desenhos = sum(1 for _m, _p, a in motor.chamadas if "--quadros" in a)

        c.post(f"/api/etapas/{quadro['id']}/reprovar", json={"comentario": "Legenda verde, uma palavra por vez."})
        c.post(f"/api/etapas/{quadro['id']}/rodar")

        de_novo = esperar(c, video, 8, "esperando_aprovacao", limite=15)
    pasta = Path(video["pasta"])
    pedido = next(ch.texto for ch in claude.chamadas if "viu o quadro-chave" in ch.texto)
    assert "Legenda verde, uma palavra por vez." in pedido
    assert json.loads((pasta / "roteiro-de-edicao.json").read_text(encoding="utf-8"))["legenda"]["destaque"] == "#22CC55"
    assert sum(1 for _m, _p, a in motor.chamadas if "--quadros" in a) == desenhos + 1 and de_novo["comentario"] is None


def test_player_com_o_roteiro_quebrado_explica_em_vez_de_cair(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["decupagem"]), motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_video_final(c, tmp_path)
        esperar(c, video, 10, "esperando_aprovacao", limite=15)
        (Path(video["pasta"]) / "roteiro-de-edicao.json").write_text("{ quebrado", encoding="utf-8")

        r = c.get(f"/api/videos/{video['id']}/video")

    assert r.status_code == 409 and "JSON" in r.json()["detail"]
