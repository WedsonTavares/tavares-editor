"""13/11, pedido do Wedson: "quando for criar um vídeo, além do custo do vídeo e dos tokens, coloque o tempo de criação dele:
demorou meia hora, uma hora, 30 minutos". O tempo vem dos logs das etapas (logs/NN-etapa-AAAAMMDD-HHMMSS.log, com a hora em
cada linha): cada rodada vai da primeira à última linha. Nada muda nas etapas, e os vídeos já feitos também ganham o tempo."""
from pathlib import Path

from servidor import tempo_de_criacao
from tests.servidor.apoio import cliente
from tests.servidor.test_embalagem import painel
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro


def log(pasta: Path, nome: str, horas: list[str]) -> None:
    (pasta / "logs").mkdir(parents=True, exist_ok=True)
    (pasta / "logs" / nome).write_text("".join(f"[{h}] passo\nlinha sem hora\n" for h in horas), encoding="utf-8")


def test_o_tempo_soma_as_rodadas_de_cada_etapa(tmp_path):
    log(tmp_path, "06-roteiro-20261113-123609.log", ["12:36:12", "12:40:00", "12:45:13"])            # 9 min 01 s
    log(tmp_path, "07-quadro-chave-20261113-130720.log", ["13:07:21", "13:16:40"])                   # 9 min 19 s
    log(tmp_path, "07-quadro-chave-20261113-133057.log", ["13:30:58", "13:31:40"])                   # 42 s (a correção)
    log(tmp_path, "09-montagem-20261113-235500.log", ["23:55:01", "23:59:59", "00:05:01"])           # 10 min, virando o dia
    (tmp_path / "logs" / "anotacao.txt").write_text("não é log de etapa", encoding="utf-8")

    r = tempo_de_criacao.resumo(tmp_path)

    assert r["trabalho_s"] == 541 + 559 + 42 + 600
    assert [(e["etapa"], e["duracao_s"], e["rodadas"]) for e in r["por_etapa"]] == [
        ("roteiro", 541, 1), ("quadro-chave", 601, 2), ("montagem", 600, 1)]
    assert r["do_comeco_ao_fim_s"] == (24 * 3600 - (12 * 3600 + 36 * 60 + 12)) + 5 * 60 + 1  # das 12:36:12 às 00:05:01


def test_sem_logs_nao_ha_tempo(tmp_path):
    assert tempo_de_criacao.resumo(tmp_path) is None


def test_o_tempo_em_palavras():
    assert tempo_de_criacao.em_palavras(45) == "45 s"
    assert tempo_de_criacao.em_palavras(29 * 60 + 2) == "29 min"
    assert tempo_de_criacao.em_palavras(3600 + 5 * 60) == "1 h 05 min"


def test_as_metricas_e_o_placar_mostram_o_tempo_de_criacao(tmp_path):
    app, _claude, _ = painel(tmp_path, ["escreve"])
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")
        metricas = c.get(f"/api/videos/{video['id']}/metricas").json()
        placar = c.get(f"/api/canais/{canal['id']}/placar").json()

    tempo = metricas["tempo_de_criacao"]
    assert tempo is not None and tempo["por_etapa"][0]["etapa"] == "roteiro" and tempo["trabalho_s"] >= 0
    linha = next(v for v in placar["videos"] if v["id"] == video["id"])
    assert linha["tempo_s"] == tempo["trabalho_s"]
