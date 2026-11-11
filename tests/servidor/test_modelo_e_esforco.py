"""Tarefa 66 (11/11, pedido do Wedson): "use sempre o Opus 5.5, e xhigh nas etapas que decidem a qualidade; médio nas
simples. Precisa ter um registro para ele não ficar perdendo qualidade". O painel chamava o Claude sem modelo nem esforço:
cada conta usava o padrão dela (hoje, uma etapa saiu no Sonnet 5.5) e o esforço era o médio em tudo. Agora o modelo e o
esforço vão em toda chamada, e o log da etapa registra os dois e quem respondeu de fato."""
import io
import json

from servidor import etapas
from servidor.claude import MODELO, ExecutorClaude, PedidoClaude, comando
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro


def opcao(argv, nome):
    return argv[argv.index(nome) + 1] if nome in argv else None


def test_o_comando_pede_sempre_o_opus_5_5_e_o_esforco_do_pedido(tmp_path):
    simples = comando("claude", PedidoClaude(pasta=tmp_path, texto="t", ferramentas=["Read"]))
    de_qualidade = comando("claude", PedidoClaude(pasta=tmp_path, texto="t", ferramentas=["Read"], esforco="xhigh"))

    assert MODELO == "claude-opus-5-5"
    assert opcao(simples, "--model") == MODELO and opcao(simples, "--effort") == "medium"
    assert opcao(de_qualidade, "--model") == MODELO and opcao(de_qualidade, "--effort") == "xhigh"
    assert "--fallback-model" not in de_qualidade  # nunca cai para outro modelo sem avisar


def test_as_etapas_que_decidem_a_qualidade_rodam_em_xhigh_e_as_simples_em_medium():
    for chave in ("micropublico", "formato", "pautas", "roteiro", "quadro-chave", "decupagem", "ajustes", "metricas"):
        assert etapas.esforco_da_etapa(chave) == "xhigh", chave
    for chave in ("pacote", "outra"):
        assert etapas.esforco_da_etapa(chave) == "medium", chave


class Processo:
    """Um `claude -p` de mentira: as linhas do stream-json, sem rodar nada."""
    def __init__(self, eventos):
        self.stdin = io.StringIO()
        self.stdout = [json.dumps(e) + "\n" for e in eventos]
        self.returncode = 0

    def wait(self):
        return 0


def test_o_executor_diz_qual_modelo_respondeu(tmp_path):
    proc = Processo([{"type": "system", "subtype": "init", "session_id": "s", "model": "claude-opus-5-5"},
                     {"type": "assistant", "message": {"model": "claude-sonnet-5-5", "content": [{"type": "text", "text": "ok"}]}},
                     {"type": "assistant", "message": {"model": "<synthetic>", "content": []}},
                     {"type": "result", "is_error": False, "result": "pronto", "session_id": "s"}])

    resultado = ExecutorClaude()._acompanhar(proc, PedidoClaude(pasta=tmp_path, texto="t", ferramentas=[]), lambda _l: None)

    assert resultado.ok and resultado.modelo == "claude-sonnet-5-5"


def roteiro_com(tmp_path, claude):
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path / "estudio"))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")
        item = c.get("/api/fila").json()["itens"][0]
        return c.get(f"/api/fila/{item['id']}/log").text


def test_o_roteiro_pede_o_opus_em_xhigh_e_o_log_registra(tmp_path):
    claude = ClaudeFalso()

    log = roteiro_com(tmp_path, claude)

    assert all(p.modelo == MODELO and p.esforco == "xhigh" for p in claude.chamadas)
    assert "Opus 5.5, esforço xhigh" in log
    assert "Atenção" not in log


def test_se_outro_modelo_responder_o_log_avisa(tmp_path):
    log = roteiro_com(tmp_path, ClaudeFalso(modelo="claude-sonnet-5-5"))

    assert "Atenção: quem respondeu foi o claude-sonnet-5-5, não o Opus 5.5" in log
