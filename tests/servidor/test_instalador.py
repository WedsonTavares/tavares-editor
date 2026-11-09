"""Instalador do Windows (tarefa 16): confere, pergunta antes de cada programa, instala as skills e prepara o painel."""
import os
import subprocess
from pathlib import Path

import pytest

from servidor.instalador import Instalador
from servidor.programas import Programas
from tests.servidor import programas_falsos as falsos

pytestmark = pytest.mark.skipif(os.name == "nt", reason="programas de mentira em sh")

TODOS = ("python3.12", "ffmpeg", "node", "npx", "git", "yt-dlp", "deno", "claude")


class Respostas:
    """Responde às perguntas do instalador pelo começo do texto e anota o que foi perguntado."""

    def __init__(self, **respostas: str):
        self.respostas = {k.lower(): v for k, v in respostas.items()}
        self.perguntas: list[str] = []

    def __call__(self, texto: str) -> str:
        self.perguntas.append(texto)
        for chave, resposta in self.respostas.items():
            if chave in texto.lower():
                return resposta
        return "n"


class Executor:
    """Roda de verdade o que está no PATH de mentira (winget, git) e imita o que baixaria da internet."""

    def __init__(self, raiz: Path):
        self.raiz = raiz
        self.comandos: list[list[str]] = []

    def __call__(self, comando: list[str], pasta: Path) -> int:
        self.comandos.append([Path(comando[0]).name, *comando[1:]])
        if comando[1:3] == ["-m", "venv"]:
            python = self.raiz / ".venv" / "bin" / "python"
            python.parent.mkdir(parents=True, exist_ok=True)
            python.write_text("", encoding="utf-8")
            return 0
        if comando[1:4] == ["-m", "pip", "install"]:
            return 0
        if Path(comando[0]).name == "npx":
            if comando[-1] == "build":
                (self.raiz / "tela" / "dist").mkdir(parents=True, exist_ok=True)
                (self.raiz / "tela" / "dist" / "index.html").write_text("<html>", encoding="utf-8")
            return 0
        return subprocess.run(comando, cwd=pasta).returncode


@pytest.fixture
def raiz(tmp_path):
    """Uma cópia mínima do repositório: pyproject, tela, skills e o lançador."""
    r = tmp_path / "Tavares Editor"
    (r / "tela" / "src").mkdir(parents=True)
    (r / "pyproject.toml").write_text('[project]\nname = "tavares-editor"\n', encoding="utf-8")
    (r / "tela" / "package.json").write_text('{"name": "tela"}', encoding="utf-8")
    (r / "tela" / "src" / "App.tsx").write_text("export {}", encoding="utf-8")
    for skill in ("fabrica-videos-dark", "humanizer", "tdd"):
        (r / "skills" / skill).mkdir(parents=True)
        (r / "skills" / skill / "SKILL.md").write_text(f"---\nname: {skill}\n---\n", encoding="utf-8")
    (r / "ABRIR_PAINEL.bat").write_text("@echo off\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    return r


def instalador(tmp_path, raiz, pasta, respostas):
    atalhos = []
    saida: list[str] = []
    (tmp_path / "Desktop").mkdir(exist_ok=True)
    executor = Executor(raiz)
    inst = Instalador(
        raiz=raiz, programas=Programas(ambiente=falsos.ambiente(tmp_path, pasta)), perguntar=respostas,
        escrever=saida.append, executar=executor, pasta_skills=tmp_path / "home" / ".claude" / "skills",
        area_de_trabalho=tmp_path / "Desktop", criar_atalho=lambda lnk, alvo, pasta_, icone: (atalhos.append((lnk, alvo)), lnk.write_text("lnk")))
    inst.saida, inst.atalhos, inst.executor = saida, atalhos, executor
    return inst


def test_lista_o_que_tem_e_o_que_falta_e_so_instala_com_sim(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, "python3.12", "node", "npx", "git")
    falsos.winget(pasta)
    respostas = Respostas(ffmpeg="s", deno="n")

    inst = instalador(tmp_path, raiz, pasta, respostas)
    inst.rodar()

    texto = "\n".join(inst.saida)
    assert "Python 3.12" in texto and "3.12.7" in texto
    assert any("Instalar FFmpeg" in p for p in respostas.perguntas)
    assert any("Instalar Deno" in p for p in respostas.perguntas)
    assert not any("Instalar Python" in p or "Instalar Node" in p for p in respostas.perguntas)
    assert [l.split()[2] for l in falsos.chamadas(pasta) if l.startswith("install")] == ["Gyan.FFmpeg"]
    assert (pasta / "ffmpeg").exists() and not (pasta / "deno").exists()
    assert "FFmpeg 7.1 instalado." in texto
    assert "Falta: yt-dlp, Deno e Claude Code." in texto


def test_cada_pergunta_aceita_so_sim_ou_nao(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, "python3.12", "node", "npx", "git", "yt-dlp", "deno", "claude")
    falsos.winget(pasta)
    respostas = iter(["talvez", "", "SIM"])
    perguntas = []

    inst = instalador(tmp_path, raiz, pasta, lambda t: (perguntas.append(t), next(respostas, "n"))[1])
    inst.rodar()

    assert sum("FFmpeg" in p for p in perguntas) == 3
    assert (pasta / "ffmpeg").exists()


def test_claude_code_pelo_instalador_oficial(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, "python3.12", "ffmpeg", "node", "npx", "git", "yt-dlp", "deno")
    falsos.winget(pasta)
    falsos.powershell(pasta)

    inst = instalador(tmp_path, raiz, pasta, Respostas(claude="s"))
    inst.rodar()

    assert (pasta / "claude").exists()
    assert "Claude Code 2.0.37 instalado." in "\n".join(inst.saida)


def test_voicestudio_faltando_so_avisa(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    respostas = Respostas()

    inst = instalador(tmp_path, raiz, pasta, respostas)
    inst.rodar()

    assert not any("VoiceStudio" in p for p in respostas.perguntas)
    assert any("VoiceStudio" in l and "não encontrado" in l for l in inst.saida)


def test_skills_so_com_permissao_e_sem_mexer_nas_outras(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    minhas = tmp_path / "home" / ".claude" / "skills"
    (minhas / "social-media-tavares").mkdir(parents=True)
    (minhas / "social-media-tavares" / "SKILL.md").write_text("minha", encoding="utf-8")

    instalador(tmp_path, raiz, pasta, Respostas(skills="n")).rodar()
    assert sorted(p.name for p in minhas.iterdir()) == ["social-media-tavares"]

    instalador(tmp_path, raiz, pasta, Respostas(skills="s")).rodar()
    assert sorted(p.name for p in minhas.iterdir()) == ["fabrica-videos-dark", "humanizer", "social-media-tavares", "tdd"]
    assert (minhas / "social-media-tavares" / "SKILL.md").read_text(encoding="utf-8") == "minha"


def test_skill_que_mudou_no_painel_pergunta_antes_de_atualizar(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    instalador(tmp_path, raiz, pasta, Respostas(skills="s")).rodar()
    (raiz / "skills" / "humanizer" / "SKILL.md").write_text("versão nova", encoding="utf-8")

    respostas = Respostas(skills="s")
    instalador(tmp_path, raiz, pasta, respostas).rodar()

    pergunta = next(p for p in respostas.perguntas if "skills" in p.lower())
    assert "humanizer" in pergunta and "fabrica-videos-dark" not in pergunta
    assert (tmp_path / "home" / ".claude" / "skills" / "humanizer" / "SKILL.md").read_text(encoding="utf-8") == "versão nova"


def test_prepara_o_painel_e_cria_o_atalho(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)

    inst = instalador(tmp_path, raiz, pasta, Respostas(painel="s"))
    inst.rodar()

    nomes = [" ".join(c) for c in inst.executor.comandos]
    assert any(c.endswith("-m venv .venv") for c in nomes)
    assert any("-m pip install" in c and c.endswith("-e .") for c in nomes)
    # o pnpm 12 sai com erro por ignorar o script do esbuild, que a tela não precisa para compilar (09/11, no pcprincipal)
    assert "npx --yes pnpm@12.18.0 install --frozen-lockfile --config.strict-dep-builds=false" in nomes
    assert "npx --yes pnpm@12.18.0 run build" in nomes
    trava = subprocess.run(["git", "config", "--get", "core.hooksPath"], cwd=raiz, capture_output=True, text=True).stdout.strip()
    assert trava == ".githooks"
    assert inst.atalhos == [(tmp_path / "Desktop" / "Tavares Editor.lnk", raiz / "ABRIR_PAINEL.bat")]
    assert "Nada foi posto para abrir com o Windows." in inst.saida


def test_rodar_de_novo_so_mostra_o_que_falta(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    (tmp_path / "AppData" / "Roaming" / "OmniVoice").mkdir(parents=True)
    instalador(tmp_path, raiz, pasta, Respostas(painel="s", skills="s")).rodar()

    respostas = Respostas()
    inst = instalador(tmp_path, raiz, pasta, respostas)
    inst.rodar()

    assert respostas.perguntas == []
    assert inst.executor.comandos == []
    assert inst.atalhos == []
    assert "Tudo pronto. Abra o painel pelo atalho Tavares Editor na Área de Trabalho." in inst.saida


def test_dependencia_nova_refaz_o_ambiente(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    instalador(tmp_path, raiz, pasta, Respostas(painel="s")).rodar()
    (raiz / "pyproject.toml").write_text('[project]\nname = "tavares-editor"\ndependencies = ["fastapi"]\n', encoding="utf-8")

    inst = instalador(tmp_path, raiz, pasta, Respostas(painel="s"))
    inst.rodar()

    nomes = [" ".join(c) for c in inst.executor.comandos]
    assert any("-m pip install" in c for c in nomes)
    assert not any("venv .venv" in c for c in nomes)  # o ambiente já existe: só as dependências
    assert not any(c.startswith("npx") for c in nomes)  # a tela não mudou


def test_sem_node_a_tela_espera(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, "python3.12", "git")

    inst = instalador(tmp_path, raiz, pasta, Respostas(painel="s"))
    inst.rodar()

    assert not any(c[0] == "npx" for c in inst.executor.comandos)
    assert any("Node" in l and "tela" in l for l in inst.saida)


def test_arquivo_a_mais_na_skill_do_usuario_nao_faz_perguntar_de_novo(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    instalador(tmp_path, raiz, pasta, Respostas(skills="s")).rodar()
    (tmp_path / "home" / ".claude" / "skills" / "humanizer" / "anotacao-minha.md").write_text("minha", encoding="utf-8")

    respostas = Respostas()
    instalador(tmp_path, raiz, pasta, respostas).rodar()

    assert not any("skills" in p.lower() for p in respostas.perguntas)


def test_a_pergunta_do_claude_code_diz_que_pode_usar_o_instalador_oficial(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, "python3.12", "ffmpeg", "node", "npx", "git", "yt-dlp", "deno")
    falsos.winget(pasta)
    respostas = Respostas()

    instalador(tmp_path, raiz, pasta, respostas).rodar()

    pergunta = next(p for p in respostas.perguntas if "Claude Code" in p)
    assert "instalador oficial" in pergunta and "https://claude.ai/install.ps1" in pergunta


def test_na_abertura_do_painel_prepara_so_o_que_mudou_sem_perguntar(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    instalador(tmp_path, raiz, pasta, Respostas(painel="s")).rodar()
    (raiz / "pyproject.toml").write_text('[project]\nname = "tavares-editor"\ndependencies = ["rich"]\n', encoding="utf-8")

    respostas = Respostas()
    inst = instalador(tmp_path, raiz, pasta, respostas)
    codigo = inst.preparar()
    de_novo = instalador(tmp_path, raiz, pasta, respostas)
    de_novo.preparar()

    nomes = [" ".join(c) for c in inst.executor.comandos]
    assert codigo == 0 and respostas.perguntas == []
    assert any("-m pip install" in c for c in nomes) and not any(c.startswith("npx") for c in nomes)
    assert de_novo.executor.comandos == [] and de_novo.saida == []  # nada mudou: abre direto, sem escrever nada


def test_tela_nova_sem_node_na_abertura_para_e_explica(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    instalador(tmp_path, raiz, pasta, Respostas(painel="s")).rodar()
    (raiz / "tela" / "src" / "App.tsx").write_text("export const nova = 1", encoding="utf-8")
    (pasta / "npx").unlink()

    inst = instalador(tmp_path, raiz, pasta, Respostas())
    codigo = inst.preparar()

    assert codigo == 1  # abrir com a tela velha sobre o servidor novo deixaria botões sem resposta
    assert any("Node.js" in l for l in inst.saida)


def test_atalho_antigo_e_refeito_na_abertura_para_poder_fixar_na_barra(tmp_path, raiz):
    pasta = falsos.caminho(tmp_path, *TODOS)
    instalador(tmp_path, raiz, pasta, Respostas(painel="s")).rodar()
    (raiz / ".venv" / "atalho-tavares.txt").unlink()  # um atalho da versão anterior, que apontava direto para o .bat

    abertura = instalador(tmp_path, raiz, pasta, Respostas())
    abertura.preparar()
    outra = instalador(tmp_path, raiz, pasta, Respostas())
    outra.preparar()

    assert abertura.atalhos == [(tmp_path / "Desktop" / "Tavares Editor.lnk", raiz / "ABRIR_PAINEL.bat")]
    assert any("barra de tarefas" in l for l in abertura.saida)
    assert outra.atalhos == [] and outra.saida == []
