"""Botão Atualizar (tarefa 17): mostra o que mudou no GitHub antes, só avança sem mesclar à força e não toca no estúdio."""
import hashlib
import os
import subprocess
from pathlib import Path

import pytest

from servidor.atualizacao import Atualizador
from servidor.instalador import EstadoDoPainel
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro


def git(pasta: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "user.name=Teste", "-c", "user.email=teste@exemplo.com", *args], cwd=pasta,
                       capture_output=True, text=True, check=True)
    return r.stdout.strip()


class Repos:
    """Três repositórios: o GitHub (origem), o Linux onde se desenvolve e o painel instalado no pcprincipal."""

    def __init__(self, tmp_path: Path):
        self.origem = tmp_path / "github.git"
        git(tmp_path, "init", "-q", "--bare", "-b", "main", str(self.origem))
        self.dev = tmp_path / "linux"
        git(tmp_path, "clone", "-q", str(self.origem), str(self.dev))
        (self.dev / "pyproject.toml").write_text('[project]\nname = "tavares-editor"\n', encoding="utf-8")
        (self.dev / "tela" / "src").mkdir(parents=True)
        (self.dev / "tela" / "src" / "App.tsx").write_text("export {}\n", encoding="utf-8")
        (self.dev / "servidor").mkdir()
        (self.dev / "servidor" / "versao.py").write_text("VERSAO = 1\n", encoding="utf-8")
        (self.dev / ".gitignore").write_text("estudio/\n.venv/\ntela/dist/\ntela/carimbo-tavares.txt\n", encoding="utf-8")
        git(self.dev, "add", "-A")
        git(self.dev, "commit", "-q", "-m", "Primeira versão")
        git(self.dev, "push", "-q", "origin", "main")
        self.painel = tmp_path / "pcprincipal" / "Tavares Editor"
        git(tmp_path, "clone", "-q", str(self.origem), str(self.painel))
        # o painel instalado: ambiente, tela compilada e o estúdio com trabalho do Wedson
        (self.painel / "tela" / "dist").mkdir(parents=True)
        (self.painel / "tela" / "dist" / "index.html").write_text("<html>", encoding="utf-8")
        estado = EstadoDoPainel(self.painel)
        estado.python.parent.mkdir(parents=True)  # .venv/bin/python no Linux, .venv\Scripts\python.exe no Windows
        estado.python.write_text("", encoding="utf-8")
        estado.marcar_ambiente()
        estado.marcar_tela()
        (self.painel / "estudio" / "Wedson" / "Roma").mkdir(parents=True)
        (self.painel / "estudio" / "Wedson" / "Roma" / "roteiro.md").write_text("roteiro aprovado", encoding="utf-8")

    def publicar(self, mensagem: str, arquivo: str = "servidor/versao.py", conteudo: str = "VERSAO = 2\n") -> None:
        (self.dev / arquivo).parent.mkdir(parents=True, exist_ok=True)
        (self.dev / arquivo).write_text(conteudo, encoding="utf-8")
        git(self.dev, "add", "-A")
        git(self.dev, "commit", "-q", "-m", mensagem)
        git(self.dev, "push", "-q", "origin", "main")


@pytest.fixture
def repos(tmp_path):
    return Repos(tmp_path)


def abrir(tmp_path, repos, **extra):
    app, *_ = montar(tmp_path, atualizador=Atualizador(repos.painel), **extra)
    return cliente(app)


def retrato(pasta: Path) -> dict:
    return {str(p.relative_to(pasta)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(pasta.rglob("*")) if p.is_file()}


def test_sem_novidade_nao_avisa(tmp_path, repos):
    with abrir(tmp_path, repos) as c:
        novidades = c.get("/api/atualizacao").json()

    assert (novidades["disponivel"], novidades["commits"], novidades["erro"]) == (False, [], None)


def test_mostra_as_mensagens_dos_commits_novos_antes_de_aplicar(tmp_path, repos):
    repos.publicar("Tarefa 99: conferência nova")
    repos.publicar("Tarefa 100: botão novo", "servidor/botao.py", "BOTAO = 1\n")

    with abrir(tmp_path, repos) as c:
        novidades = c.get("/api/atualizacao").json()

    assert novidades["disponivel"] is True
    assert [m["mensagem"] for m in novidades["commits"]] == ["Tarefa 100: botão novo", "Tarefa 99: conferência nova"]
    assert (repos.painel / "servidor" / "versao.py").read_text(encoding="utf-8") == "VERSAO = 1\n"  # ainda não aplicou


def test_aplicar_traz_a_versao_nova_e_nao_toca_no_estudio_nem_nos_dados(tmp_path, repos):
    repos.publicar("Tarefa 99: conferência nova")
    estudio = retrato(repos.painel / "estudio")
    with abrir(tmp_path, repos) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio-wedson")}).json()
        dados = tmp_path / "dados"
        (dados / "contas" / "Wedson").mkdir(parents=True)
        (dados / "contas" / "Wedson" / ".credentials.json").write_text("{}", encoding="utf-8")
        sem_banco = lambda: {k: v for k, v in retrato(dados).items() if not k.startswith("tavares.db")}  # noqa: E731
        antes_dos_dados = sem_banco()

        r = c.post("/api/atualizacao/aplicar")
        depois = c.get("/api/atualizacao").json()

        assert r.status_code == 200, r.text
        assert (r.json()["commits"], r.json()["reabrir"]) == (1, True)
        assert (repos.painel / "servidor" / "versao.py").read_text(encoding="utf-8") == "VERSAO = 2\n"
        assert depois["disponivel"] is False
        assert retrato(repos.painel / "estudio") == estudio
        assert sem_banco() == antes_dos_dados  # o banco muda só pela pausa da fila, logo abaixo
        assert c.get("/api/perfis").json() == [perfil]
        assert c.get("/api/fila").json()["pausada"] is True  # nada roda com o código novo até reabrir


def test_mudanca_local_e_guardada_e_a_atualizacao_segue(tmp_path, repos):
    """Tarefa 49 (10/11: um Claude mexeu num pedido do painel instalado e o Atualizar travou; "deixe liso"): a mudança
    feita no PC fica guardada (o .patch e a cópia do arquivo) e a atualização avança, sem perder nada."""
    repos.publicar("Tarefa 99: conferência nova")
    (repos.painel / "servidor" / "versao.py").write_text("VERSAO = 'mexida no pc'\n", encoding="utf-8")

    with abrir(tmp_path, repos) as c:
        novidades = c.get("/api/atualizacao").json()
        r = c.post("/api/atualizacao/aplicar")

    assert novidades["mudancas_locais"] == ["servidor/versao.py"]
    assert r.status_code == 200, r.text
    assert (repos.painel / "servidor" / "versao.py").read_text(encoding="utf-8") == "VERSAO = 2\n"  # a versão do GitHub
    guardadas = Path(r.json()["guardadas"])
    assert (guardadas / "arquivos" / "servidor" / "versao.py").read_text(encoding="utf-8") == "VERSAO = 'mexida no pc'\n"
    assert "mexida no pc" in (guardadas / "mudancas.patch").read_text(encoding="utf-8")
    assert "servidor/versao.py" in (guardadas / "LEIA-ME.txt").read_text(encoding="utf-8")


def test_commit_feito_so_no_pc_nao_e_mesclado_a_forca(tmp_path, repos):
    repos.publicar("Tarefa 99: conferência nova")
    (repos.painel / "servidor" / "local.py").write_text("X = 1\n", encoding="utf-8")
    git(repos.painel, "add", "-A")
    git(repos.painel, "commit", "-q", "-m", "Mexida no pcprincipal")
    cabeca = git(repos.painel, "rev-parse", "HEAD")

    with abrir(tmp_path, repos) as c:
        r = c.post("/api/atualizacao/aplicar")

    assert r.status_code == 409 and "commit" in r.json()["detail"]
    assert git(repos.painel, "rev-parse", "HEAD") == cabeca


def test_quando_as_bibliotecas_mudam_a_abertura_seguinte_prepara(tmp_path, repos):
    repos.publicar("Tarefa 101: biblioteca nova", "pyproject.toml", '[project]\nname = "tavares-editor"\ndependencies = ["rich"]\n')

    with abrir(tmp_path, repos) as c:
        r = c.post("/api/atualizacao/aplicar").json()

    assert (r["dependencias"], r["tela"]) == (True, False)


def test_tela_nova_e_recompilada_na_abertura(tmp_path, repos):
    repos.publicar("Tarefa 102: tela nova", "tela/src/App.tsx", "export const novo = 1\n")

    with abrir(tmp_path, repos) as c:
        r = c.post("/api/atualizacao/aplicar").json()

    assert (r["dependencias"], r["tela"]) == (False, True)


def test_nao_aplica_com_uma_etapa_rodando(tmp_path, repos):
    repos.publicar("Tarefa 99: conferência nova")
    claude = ClaudeFalso(cenarios=["lento"])
    with abrir(tmp_path, repos, claude=claude) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "rodando")

        r = c.post("/api/atualizacao/aplicar")
        claude.liberar.set()

    assert r.status_code == 409 and "Roteiro" in r.json()["detail"]


def test_pasta_que_nao_veio_pelo_git_explica(tmp_path):
    solta = tmp_path / "zip"
    solta.mkdir()
    app, *_ = montar(tmp_path, atualizador=Atualizador(solta))
    with cliente(app) as c:
        novidades = c.get("/api/atualizacao").json()
        r = c.post("/api/atualizacao/aplicar")

    assert novidades["disponivel"] is False and "INSTALAR.bat" in novidades["erro"]
    assert r.status_code == 409


def test_sem_internet_avisa_sem_quebrar(tmp_path, repos):
    git(repos.painel, "remote", "set-url", "origin", str(tmp_path / "nao-existe.git"))

    with abrir(tmp_path, repos) as c:
        novidades = c.get("/api/atualizacao").json()

    assert novidades["disponivel"] is False and "GitHub" in novidades["erro"]


@pytest.mark.skipif(os.name == "nt", reason="o git parado é um script sh (só no Linux)")
def test_git_que_nao_responde_vira_aviso_e_nao_erro(tmp_path):
    painel = tmp_path / "painel"
    (painel / ".git").mkdir(parents=True)
    git_parado = tmp_path / "git"
    git_parado.write_text("#!/bin/sh\nsleep 5\n", encoding="utf-8")
    git_parado.chmod(0o755)
    app, *_ = montar(tmp_path, atualizador=Atualizador(painel, git=str(git_parado), espera_s=0.3))
    with cliente(app) as c:
        novidades = c.get("/api/atualizacao").json()
        r = c.post("/api/atualizacao/aplicar")

    assert novidades["disponivel"] is False and "demorou" in novidades["erro"]
    assert r.status_code == 409 and "demorou" in r.json()["detail"]
