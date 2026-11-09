"""O executor de verdade do Claude Code, com um `claude` de mentira que registra como foi chamado."""
import json
import os
import stat
from pathlib import Path

import pytest

from servidor.claude import ClaudeNaoInstalado, ExecutorClaude, PedidoClaude

CLAUDE_DE_MENTIRA = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
Path({registro!r}).write_text(json.dumps({{"argv": sys.argv[1:], "cwd": os.getcwd(), "stdin": sys.stdin.read(),
                                         "config": os.environ.get("CLAUDE_CONFIG_DIR")}}))
print(json.dumps({{"type": "system", "subtype": "init", "session_id": "sessao-abc"}}))
print(json.dumps({{"type": "assistant", "message": {{"content": [
    {{"type": "text", "text": "Lendo o CONTEXTO.md do canal"}},
    {{"type": "tool_use", "name": "Write", "input": {{"file_path": "roteiro.md"}}}}]}}}}))
print(json.dumps({{"type": "result", "is_error": {erro}, "result": {texto!r}, "session_id": "sessao-abc"}}))
"""


@pytest.fixture
def claude(tmp_path):
    if os.name == "nt":
        pytest.skip("o claude de mentira é um script com shebang (só no Linux)")

    def montar(erro=False, texto="Limite de uso atingido"):
        registro = tmp_path / "registro.json"
        exe = tmp_path / "claude"
        exe.write_text(CLAUDE_DE_MENTIRA.format(registro=str(registro), erro=erro, texto=texto), encoding="utf-8")
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
        return ExecutorClaude(executavel=str(exe)), registro
    return montar


def opcao(argv: list[str], nome: str) -> str | None:
    """O valor de uma opção da linha de comando, sem depender da ordem."""
    return argv[argv.index(nome) + 1] if nome in argv else None


def pedido(tmp_path, **extra):
    pasta = tmp_path / "video"
    pasta.mkdir(exist_ok=True)
    return PedidoClaude(pasta=pasta, texto="Escreva o roteiro.", ferramentas=["Read", "Write"],
                        pastas_extras=[tmp_path / "canal"], **extra)


def test_roda_na_pasta_do_video_com_as_ferramentas_da_etapa_e_sem_pular_permissoes(tmp_path, claude):
    executor, registro = claude()
    eventos = []

    resultado = executor.rodar(pedido(tmp_path), eventos.append)

    chamada = json.loads(registro.read_text())
    assert chamada["cwd"] == str(tmp_path / "video")
    assert chamada["stdin"] == "Escreva o roteiro."
    argv = chamada["argv"]
    assert "-p" in argv and opcao(argv, "--output-format") == "stream-json"
    assert opcao(argv, "--allowedTools") == "Read,Write" and opcao(argv, "--add-dir") == str(tmp_path / "canal")
    assert not any("dangerously" in a for a in chamada["argv"])
    assert (resultado.ok, resultado.sessao) == (True, "sessao-abc")
    assert eventos == ["Lendo o CONTEXTO.md do canal · [Write] roteiro.md"]


def test_retoma_a_sessao_e_usa_a_conta_pedida(tmp_path, claude):
    executor, registro = claude()

    executor.rodar(pedido(tmp_path, sessao="sessao-1", config_dir=tmp_path / "conta-wedson81"), lambda _: None)

    chamada = json.loads(registro.read_text())
    assert opcao(chamada["argv"], "--resume") == "sessao-1"
    assert chamada["config"] == str(tmp_path / "conta-wedson81")


def test_erro_do_claude_vira_mensagem_da_etapa(tmp_path, claude):
    executor, _ = claude(erro=True)

    resultado = executor.rodar(pedido(tmp_path), lambda _: None)

    assert resultado.ok is False and resultado.mensagem == "Limite de uso atingido"


def test_sem_claude_instalado_avisa(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(ClaudeNaoInstalado):
        ExecutorClaude().rodar(pedido(tmp_path), lambda _: None)


@pytest.mark.parametrize("mensagem, hora", [
    ("5-hour limit reached ∙ resets 3pm", 15),
    ("You've hit your limit · resets 11am (America/Sao_Paulo)", 11),
    ("Weekly limit reached ∙ resets Oct 9, 7am", 7),
])
def test_limite_de_uso_vira_bloqueio_com_a_hora_de_renovar(tmp_path, claude, mensagem, hora):
    executor, _ = claude(erro=True, texto=mensagem)

    resultado = executor.rodar(pedido(tmp_path), lambda _: None)

    assert resultado.limite is True and resultado.renova_em.hour == hora
    assert resultado.sessao == "sessao-abc"


def test_limite_sem_horario_tambem_e_reconhecido(tmp_path, claude):
    executor, _ = claude(erro=True, texto="Claude AI usage limit reached")

    resultado = executor.rodar(pedido(tmp_path), lambda _: None)

    assert resultado.limite is True and resultado.renova_em is None


def test_o_limite_semanal_do_claude_e_reconhecido_com_dia_e_fuso(tmp_path, claude):
    """A mensagem que apareceu no pcprincipal em 08/11."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    executor, _ = claude(erro=True, texto="You've hit your weekly limit · resets Nov 13, 7am (America/Sao_Paulo)")

    resultado = executor.rodar(pedido(tmp_path), lambda _: None)

    hoje = datetime.now()
    esperado = datetime(hoje.year if (hoje.month, hoje.day) <= (11, 13) else hoje.year + 1, 11, 13, 7,
                        tzinfo=ZoneInfo("America/Sao_Paulo")).astimezone().replace(tzinfo=None)
    assert resultado.limite is True and resultado.renova_em == esperado


@pytest.mark.skipif(os.name == "nt", reason="o claude de mentira é um script com shebang (só no Linux)")
def test_o_aviso_de_limite_do_claude_vale_mesmo_com_texto_novo(tmp_path):
    exe = tmp_path / "claude"
    exe.write_text("""#!/usr/bin/env python3
import json, sys
sys.stdin.read()
print("[mcp-sdk] SEP-2352: stored OAuth credential has no 'issuer' stamp (pre-upgrade storage).")
print(json.dumps({"type": "assistant", "error": "rate_limit", "session_id": "s", "message": {"content": [
    {"type": "text", "text": "You've hit your session limit · resets 3pm"}]}}))
print(json.dumps({"type": "result", "is_error": True, "result": "acabou", "session_id": "s"}))
""", encoding="utf-8")
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    eventos = []

    resultado = ExecutorClaude(executavel=str(exe)).rodar(pedido(tmp_path), eventos.append)

    assert resultado.limite is True and resultado.renova_em.hour == 15
    assert not any("mcp-sdk" in e for e in eventos)  # ruído do Claude Code, não vai para o log


def test_a_resposta_final_do_claude_volta_no_resultado(tmp_path, claude):
    executor, _ = claude(erro=False, texto="O gancho usa o número no primeiro segundo.")

    resultado = executor.rodar(pedido(tmp_path), lambda _: None)

    assert resultado.ok is True and resultado.texto == "O gancho usa o número no primeiro segundo."


def test_so_leitura_proibe_escrever_editar_e_rodar_comandos(tmp_path, claude):
    executor, registro = claude(erro=False, texto="ok")

    executor.rodar(pedido(tmp_path, so_leitura=True), lambda _: None)

    argv = json.loads(registro.read_text())["argv"]
    proibidas = opcao(argv, "--disallowedTools").split(",")
    assert {"Write", "Edit", "Bash"} <= set(proibidas)
    assert opcao(argv, "--permission-mode") != "acceptEdits"


def test_o_log_mostra_o_texto_inteiro_e_as_buscas_para_acompanhar_ao_vivo():
    from servidor.claude import _resumo
    evento = {"type": "assistant", "message": {"content": [
        {"type": "text", "text": "Vou conferir Suetônio.\nDepois escrevo o gancho."},
        {"type": "tool_use", "name": "WebSearch", "input": {"query": "Suetônio Augusto 16 remadores"}},
        {"type": "tool_use", "name": "WebFetch", "input": {"url": "https://penelope.uchicago.edu/suetonius"}},
        {"type": "tool_use", "name": "Skill", "input": {"skill": "humanizer"}}]}}

    linha = _resumo(evento)

    assert "Vou conferir Suetônio.\nDepois escrevo o gancho." in linha
    assert "[WebSearch] Suetônio Augusto 16 remadores" in linha
    assert "[WebFetch] https://penelope.uchicago.edu/suetonius" in linha and "[Skill] humanizer" in linha
