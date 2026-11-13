"""12/11, pedido do Wedson depois de o quadro-chave do vídeo 04 do Lupa cair duas vezes por falta de internet (ENOTFOUND às
23:01, ECONNRESET às 23:13), cada uma depois de uns 7 minutos de trabalho: "pode dar melhoria, inclusive fechar sem querer
ou queda de energia"; "tá caindo tudo".

- A internet cai no meio: o painel espera e continua a mesma conversa do Claude de onde parou, algumas vezes, antes de dar
  a etapa por falha. Antes, a etapa falhava e o "Tentar de novo" recomeçava do zero.
- O painel fecha no meio, sem querer, ou a luz cai: a conversa do Claude fica anotada assim que começa; na próxima
  abertura, a etapa volta para a fila e continua a mesma conversa, em vez de recomeçar."""
from pathlib import Path

from servidor import etapas
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro


def test_a_internet_cai_no_meio_e_o_painel_continua_a_mesma_conversa(tmp_path, monkeypatch):
    monkeypatch.setattr(etapas, "ESPERAS_DA_REDE", (0, 0, 0, 0))
    claude = ClaudeFalso(cenarios=["rede", "escreve"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    segunda = claude.chamadas[1]
    assert segunda.sessao == "sessao-1" and segunda.texto.startswith(etapas.CONTINUAR_DEPOIS_DA_QUEDA)
    logs = (Path(video["pasta"]) / "logs").glob("06-roteiro-*.log")
    assert any("A conexão com o Claude caiu" in l.read_text(encoding="utf-8") for l in logs)


def test_se_a_internet_nao_volta_a_etapa_falha_e_diz_por_que(tmp_path, monkeypatch):
    monkeypatch.setattr(etapas, "ESPERAS_DA_REDE", (0, 0))
    claude = ClaudeFalso(cenarios=["rede"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        falhou = esperar(c, video, 6, "falhou")

    assert len(claude.chamadas) == 3  # a primeira e mais duas, uma depois de cada espera
    assert "ECONNRESET" in falhou["mensagem"]


def test_o_erro_que_nao_e_de_rede_falha_na_hora_como_sempre(tmp_path, monkeypatch):
    monkeypatch.setattr(etapas, "ESPERAS_DA_REDE", (0, 0))
    claude = ClaudeFalso(cenarios=["falha"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "falhou")

    assert len(claude.chamadas) == 1


def test_fechar_no_meio_ou_faltar_luz_e_na_volta_continua_a_mesma_conversa(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    app, _, desligou = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "rodando")
        c.post("/api/sistema/fechar")  # o mesmo estado que a luz caindo: a etapa fica "rodando" no banco
        assert desligou.wait(3)

    de_novo = ClaudeFalso(cenarios=["escreve"])
    app, *_ = montar(tmp_path, claude=de_novo)
    with cliente(app) as c:
        c.post("/api/fila/retomar")
        esperar(c, video, 6, "esperando_aprovacao")

    primeira = de_novo.chamadas[0]
    assert primeira.sessao == "sessao-1" and primeira.texto.startswith(etapas.CONTINUAR_DEPOIS_DA_QUEDA)
