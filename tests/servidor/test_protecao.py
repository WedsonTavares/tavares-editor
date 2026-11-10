"""Tarefa 49: o painel se protege do Claude que ele mesmo roda e abre. Em 10/11, o quadro-chave do vídeo 11 falhou porque o
Claude tentou gerar o projeto por um script (as etapas não têm terminal); o terminal aberto pela pasta do vídeo, para
perguntar por quê, editou um arquivo do próprio painel, e o Atualizar travou. Pedido do Wedson: "corrija esses erros e não
deixe acontecer de novo; deixe tudo liso"."""
import json
from pathlib import Path

from servidor import protecao
from servidor.claude import usou_a_skill
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_contas import cadastrar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro


def test_a_regra_de_pasta_no_formato_do_claude_code():
    """No Windows, o Claude Code compara os caminhos na forma /c/Users/...; o absoluto leva // na frente."""
    assert protecao.regra_de_edicao(r"C:\Users\wedso\Desktop\Tavares Editor") == "Edit(//c/Users/wedso/Desktop/Tavares Editor/**)"
    assert protecao.regra_de_edicao("/home/wedson/Tavares Editor/") == "Edit(//home/wedson/Tavares Editor/**)"


def test_o_terminal_aberto_pelo_painel_nao_mexe_no_painel_nem_nos_dados(tmp_path):
    app, sistema, _ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        cadastrar(c, "Wedson")
        video = criar_video(c, criar_canal(c, tmp_path))
        c.post(f"/api/videos/{video['id']}/terminal")

    _, pasta, _conta, comando = next(p for p in sistema.pedidos if p[0] == "abrir_terminal")
    assert pasta == Path(video["pasta"]) and comando[:2] == ["claude", "--settings"]
    regras = json.loads(Path(comando[2]).read_text(encoding="utf-8"))["permissions"]
    assert regras["blockWritesOutsideWorkingDirectories"] is True  # só escreve na pasta do vídeo
    assert protecao.regra_de_edicao(protecao.PAINEL) in regras["deny"]  # nem pelo terminal no código do painel
    assert len(regras["deny"]) == 2  # e nos dados (banco, contas, chaves)


def test_toda_conta_ganha_as_regras_do_painel(tmp_path):
    """O CLAUDE.md da conta vale em toda sessão dela: nas etapas e no terminal."""
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]))
    with cliente(app) as c:
        conta = cadastrar(c, "Wedson")[0]

    regras = (Path(conta["pasta"]) / "CLAUDE.md").read_text(encoding="utf-8")
    assert str(protecao.PAINEL) in regras and "humanizer" in regras and "nunca gere arquivo por script" in regras


def test_as_regras_da_conta_nao_apagam_um_claude_md_que_ja_existia(tmp_path):
    conta = tmp_path / "conta"
    conta.mkdir()
    (conta / "CLAUDE.md").write_text("minhas notas\n", encoding="utf-8")

    protecao.gravar_instrucoes(conta, tmp_path / "dados")
    antes = (conta / "CLAUDE.md").stat().st_mtime_ns
    protecao.gravar_instrucoes(conta, tmp_path / "dados")  # de novo: igual, não reescreve

    assert (conta / "CLAUDE.antes-do-painel.md").read_text(encoding="utf-8") == "minhas notas\n"
    assert (conta / "CLAUDE.md").read_text(encoding="utf-8").startswith(protecao.MARCA)
    assert (conta / "CLAUDE.md").stat().st_mtime_ns == antes


def rodar_executor(tmp_path, monkeypatch, **pedido):
    """O executor de verdade, com o processo do Claude trocado por um de mentira (roda no Windows e no Linux)."""
    import io

    import servidor.claude as modulo
    chamada = {}

    class ProcessoFalso:
        returncode, pid = 0, 0

        def __init__(self, cmd, **_kw):
            chamada["cmd"] = cmd
            self.stdin = io.StringIO()
            eventos = [{"type": "assistant", "session_id": "s", "message": {"content": [
                           {"type": "tool_use", "name": "Skill", "input": {"skill": "humanizer"}}]}},
                       {"type": "result", "is_error": False, "result": "ok", "session_id": "s"}]
            self.stdout = io.StringIO("".join(json.dumps(e) + "\n" for e in eventos))

        def wait(self, timeout=None):
            return 0

    monkeypatch.setattr(modulo.subprocess, "Popen", ProcessoFalso)
    monkeypatch.setattr(modulo, "encerrar_arvore", lambda _proc: None)
    resultado = modulo.ExecutorClaude(executavel="claude").rodar(
        modulo.PedidoClaude(pasta=tmp_path, texto="Escreva.", **pedido), lambda _linha: None)
    return chamada["cmd"], resultado


def test_a_etapa_nem_ve_o_terminal_e_recebe_o_aviso_de_como_trabalhar(tmp_path, monkeypatch):
    """A causa da falha do vídeo 11: o Claude da etapa tentou um script (Bash), foi barrado três vezes e a etapa falhou."""
    cmd, resultado = rodar_executor(tmp_path, monkeypatch, ferramentas=["Read", "Write", "Edit", "Skill"])

    assert cmd[cmd.index("--disallowedTools") + 1] == "Bash,PowerShell"
    aviso = cmd[cmd.index("--append-system-prompt") + 1]
    assert "nunca gere arquivo por script" in aviso and "CONTEXTO.md" in aviso
    assert resultado.ok and resultado.skills == ["humanizer"]  # o painel sabe quais skills o Claude carregou


def test_a_conversa_tambem_nao_ve_o_powershell(tmp_path, monkeypatch):
    cmd, _ = rodar_executor(tmp_path, monkeypatch, ferramentas=["Read", "Glob"], so_leitura=True)

    assert {"Write", "Edit", "Bash", "PowerShell"} <= set(cmd[cmd.index("--disallowedTools") + 1].split(","))
    assert "--append-system-prompt" not in cmd


def test_a_skill_com_o_nome_do_plugin_tambem_conta():
    assert usou_a_skill(["fabrica-videos-dark", "humanizer"], "humanizer")
    assert usou_a_skill(["mattpocock:humanizer"], "humanizer")
    assert not usou_a_skill(["fabrica-videos-dark"], "humanizer") and not usou_a_skill(None, "humanizer")


# ------------------------------------------------------------------------------------- o humanizer conferido
def test_roteiro_sem_humanizer_o_painel_pede_de_novo_na_mesma_sessao(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve+sem_humanizer", "humaniza"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert len(claude.chamadas) == 2
    de_novo = claude.chamadas[1]
    assert de_novo.sessao == "sessao-1" and "skill humanizer" in de_novo.texto and "roteiro.md" in de_novo.texto


def test_se_pular_o_humanizer_de_novo_a_etapa_falha_com_o_motivo(tmp_path):
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve+sem_humanizer", "nao_humaniza"]))
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        falhou = esperar(c, video, 6, "falhou")

    assert "humanizer" in falhou["mensagem"]


def test_com_o_humanizer_carregado_nao_pede_nada_a_mais(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve+com_humanizer"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")

    assert len(claude.chamadas) == 1


def test_pacote_sem_humanizer_tambem_e_conferido(tmp_path):
    from tests.servidor.apoio import ConferenteFalso, MotorFalso
    from tests.servidor.test_pacote import ate_o_pacote
    claude = ClaudeFalso(cenarios=["escreve", "projeto", "pacote+sem_humanizer", "humaniza"])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")

    assert "pacote.json" in claude.chamadas[3].texto and claude.chamadas[3].sessao is not None
