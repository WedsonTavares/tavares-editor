"""Tela Programas (tarefa 16): o que está instalado, a versão, o que falta e o Instalar com confirmação."""
import os
import time

import pytest

from servidor.programas import Programas
from tests.servidor import programas_falsos as falsos
from tests.servidor.apoio import cliente, montar

pytestmark = pytest.mark.skipif(os.name == "nt", reason="programas de mentira em sh")


@pytest.fixture
def pc(tmp_path):
    """Um PC com Python, FFmpeg e Node, o winget e mais nada."""
    pasta = falsos.caminho(tmp_path, "python3.12", "ffmpeg", "node")
    falsos.winget(pasta)
    falsos.powershell(pasta)
    return pasta


def abrir(tmp_path, pasta):
    app, *_ = montar(tmp_path, programas=Programas(ambiente=falsos.ambiente(tmp_path, pasta)))
    return cliente(app)


def por_id(resposta) -> dict:
    return {p["id"]: p for p in resposta.json()["programas"]}


def esperar_instalacao(c, timeout=15):
    fim = time.monotonic() + timeout
    while time.monotonic() < fim:
        if not c.get("/api/programas/instalacao").json()["rodando"]:
            return
        time.sleep(0.05)
    raise AssertionError("a instalação não terminou")


def test_mostra_a_versao_do_que_esta_instalado_e_o_que_falta(tmp_path, pc):
    with abrir(tmp_path, pc) as c:
        programas = por_id(c.get("/api/programas"))

    assert (programas["python"]["situacao"], programas["python"]["versao"]) == ("instalado", "3.12.7")
    assert (programas["ffmpeg"]["situacao"], programas["ffmpeg"]["versao"]) == ("instalado", "7.1")
    assert (programas["node"]["situacao"], programas["node"]["versao"]) == ("instalado", "22.11.0")
    assert {programas[i]["situacao"] for i in ("git", "ytdlp", "deno", "claude")} == {"falta"}
    assert [p["nome"] for p in c.get("/api/programas").json()["programas"]][:2] == ["Python 3.12", "FFmpeg"]


def test_voicestudio_so_avisa_e_nao_tem_instalar(tmp_path, pc):
    with abrir(tmp_path, pc) as c:
        voicestudio = por_id(c.get("/api/programas"))["voicestudio"]
        r = c.post("/api/programas/voicestudio/instalar")

    assert (voicestudio["situacao"], voicestudio["so_avisa"], voicestudio["pode_instalar"]) == ("falta", True, False)
    assert "VoiceStudio" in voicestudio["mensagem"]
    assert r.status_code == 400


def test_voicestudio_aparece_quando_a_pasta_dele_existe(tmp_path, pc):
    (tmp_path / "AppData" / "Roaming" / "OmniVoice").mkdir(parents=True)

    with abrir(tmp_path, pc) as c:
        voicestudio = por_id(c.get("/api/programas"))["voicestudio"]

    assert voicestudio["situacao"] == "instalado"


def test_instalar_roda_o_winget_e_confere_de_novo(tmp_path, pc):
    with abrir(tmp_path, pc) as c:
        r = c.post("/api/programas/deno/instalar")
        esperar_instalacao(c)
        deno = por_id(c.get("/api/programas"))["deno"]
        log = c.get("/api/programas/instalacao").json()["log"]

    assert r.status_code == 202
    assert (deno["situacao"], deno["versao"]) == ("instalado", "2.5.6")
    assert falsos.chamadas(pc) == ["install --id DenoLand.Deno --exact --source winget --accept-package-agreements "
                                   "--accept-source-agreements --disable-interactivity"]
    assert "Instalado com êxito" in log


def test_claude_code_sem_pacote_no_winget_vem_pelo_instalador_oficial(tmp_path, pc):
    with abrir(tmp_path, pc) as c:
        c.post("/api/programas/claude/instalar")
        esperar_instalacao(c)
        claude = por_id(c.get("/api/programas"))["claude"]

    assert (claude["situacao"], claude["versao"]) == ("instalado", "2.0.37")
    assert falsos.chamadas(pc)[0].startswith("show --id Anthropic.ClaudeCode")
    assert falsos.chamadas(pc, "powershell") == ["-NoProfile -ExecutionPolicy Bypass -Command irm https://claude.ai/install.ps1 | iex"]


def test_claude_code_vem_pelo_winget_quando_houver_pacote(tmp_path, pc):
    falsos.winget(pc, sem_claude_code=False)

    with abrir(tmp_path, pc) as c:
        c.post("/api/programas/claude/instalar")
        esperar_instalacao(c)

    assert any(l.startswith("install --id Anthropic.ClaudeCode") for l in falsos.chamadas(pc))
    assert falsos.chamadas(pc, "powershell") == []


def test_instalacao_que_falha_mostra_o_erro(tmp_path, pc):
    falsos.winget(pc, falha="Git.Git")

    with abrir(tmp_path, pc) as c:
        c.post("/api/programas/git/instalar")
        esperar_instalacao(c)
        git = por_id(c.get("/api/programas"))["git"]

    assert git["situacao"] == "falta"
    assert "1603" in git["mensagem"]


def test_uma_instalacao_por_vez(tmp_path, pc):
    falsos.winget(pc, espera=1.0)

    with abrir(tmp_path, pc) as c:
        primeira = c.post("/api/programas/git/instalar")
        segunda = c.post("/api/programas/deno/instalar")
        rodando = c.get("/api/programas").json()
        esperar_instalacao(c)

    assert (primeira.status_code, segunda.status_code) == (202, 409)
    assert "Git" in segunda.json()["detail"]
    assert {p["id"]: p["situacao"] for p in rodando["programas"]}["git"] == "instalando"


def test_o_que_ja_esta_instalado_nao_instala_de_novo(tmp_path, pc):
    with abrir(tmp_path, pc) as c:
        r = c.post("/api/programas/ffmpeg/instalar")

    assert r.status_code == 400
    assert falsos.chamadas(pc) == []


def test_sem_winget_explica_como_conseguir(tmp_path):
    pasta = falsos.caminho(tmp_path, "python3.12")

    with abrir(tmp_path, pasta) as c:
        lista = c.get("/api/programas").json()
        r = c.post("/api/programas/ffmpeg/instalar")

    assert lista["winget"] is False
    assert r.status_code == 409
    assert "Instalador de Aplicativo" in r.json()["detail"]


def test_programa_desconhecido(tmp_path, pc):
    with abrir(tmp_path, pc) as c:
        assert c.post("/api/programas/photoshop/instalar").status_code == 404


def test_fechar_o_painel_para_a_instalacao(tmp_path, pc):
    falsos.winget(pc, espera=30)
    app, _, _ = montar(tmp_path, programas=Programas(ambiente=falsos.ambiente(tmp_path, pc)))

    with cliente(app) as c:
        c.post("/api/programas/git/instalar")
        time.sleep(0.3)
        inicio = time.monotonic()
    # o "with" fecha o painel: nada fica rodando, e fecha na hora

    assert time.monotonic() - inicio < 10
    assert not (pc / "git").exists()


def test_a_confirmacao_diz_por_onde_cada_programa_instala(tmp_path, pc):
    with abrir(tmp_path, pc) as c:
        programas = por_id(c.get("/api/programas"))

    assert programas["deno"]["como_instala"] == "pelo winget"
    assert "instalador oficial" in programas["claude"]["como_instala"]
    assert "https://claude.ai/install.ps1" in programas["claude"]["como_instala"]


def test_no_windows_o_git_sem_o_git_bash_conta_como_faltando(tmp_path, monkeypatch):
    import servidor.programas as modulo
    monkeypatch.setattr(modulo, "WINDOWS", True)
    git = tmp_path / "Git"
    (git / "cmd").mkdir(parents=True)
    falsos.programa(git / "cmd", "git")
    amb = {"PATH": str(git / "cmd")}

    sem_bash = Programas(ambiente=amb).conferir("git")
    (git / "bin").mkdir()
    (git / "bin" / "bash.exe").write_text("", encoding="utf-8")
    com_bash = Programas(ambiente=amb).conferir("git")

    assert (sem_bash.encontrado, "Git Bash" in (sem_bash.aviso or "")) == (False, True)
    assert (com_bash.encontrado, com_bash.versao) == (True, "2.47.0")
