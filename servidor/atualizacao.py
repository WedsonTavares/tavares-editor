"""Botão Atualizar (tarefa 17, decisão Q23): busca as novidades no GitHub, mostra as mensagens dos commits novos e,
quando você manda aplicar, só avança (fast-forward): nunca mescla à força nem apaga mudança feita no PC.

Tarefa 49 (pedido do Wedson em 10/11: "era pra ter atualizado apenas"; "deixe liso"): arquivo do painel mudado neste PC
não trava mais a atualização. Antes de avançar, o painel guarda a mudança (o .patch e uma cópia de cada arquivo) numa pasta
com a data, em mudancas-guardadas/ da pasta de dados, devolve o arquivo à versão do GitHub e segue. Nada se perde.

O estúdio e a pasta de dados ficam fora do Git (.gitignore e %LOCALAPPDATA%), então o Atualizar não toca neles.
Bibliotecas e tela novas são preparadas na abertura seguinte do painel (ABRIR_PAINEL.bat chama o instalador com
--preparar), com o servidor desligado: nada é trocado embaixo do painel rodando.
"""
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from servidor.instalador import EstadoDoPainel
from servidor.programas import SEM_JANELA

RAIZ = Path(__file__).resolve().parents[1]
SEM_CLONE = ("Esta pasta do painel não veio do GitHub pelo Git, então o Atualizar não funciona nela. Baixe o INSTALAR.bat "
             "do GitHub e rode: ele baixa o painel de novo na Área de Trabalho.")
SEM_GITHUB = "Não consegui falar com o GitHub (sem internet ou sem login). Tente de novo mais tarde."
DEMOROU = "O Git demorou demais para responder. Tente de novo daqui a pouco."


class NaoAtualiza(Exception):
    @property
    def mensagem(self) -> str:
        return str(self)


@dataclass
class Commit:
    hash: str
    mensagem: str
    data: str


@dataclass
class Aplicada:
    commits: int
    reabrir: bool
    dependencias: bool  # a próxima abertura atualiza as bibliotecas do Python
    tela: bool          # a próxima abertura recompila a tela
    guardadas: str | None = None  # tarefa 49: a pasta com a mudança feita neste PC, guardada antes de atualizar


@dataclass
class Novidades:
    disponivel: bool
    commits: list[Commit] = field(default_factory=list)
    mudancas_locais: list[str] = field(default_factory=list)
    erro: str | None = None


class Atualizador:
    def __init__(self, raiz: Path = RAIZ, git: str | None = None, espera_s: float = 30, guardar_em: Path | None = None):
        self.raiz = raiz
        self.git = git
        self.espera_s = espera_s  # a busca no GitHub pode levar 4 vezes isso
        self.guardar_em = guardar_em  # onde a mudança feita neste PC fica guardada (o painel aponta para a pasta de dados)

    def _git(self, *args: str, vezes: float = 1) -> subprocess.CompletedProcess:
        exe = self.git or shutil.which("git")
        if not exe:
            raise NaoAtualiza("O Git não está instalado. Abra a tela Programas e instale o Git.")
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}  # nunca fica esperando senha no terminal escondido
        try:
            return subprocess.run([exe, "-c", "core.quotepath=off", *args], cwd=self.raiz, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=self.espera_s * vezes, env=env, **SEM_JANELA)
        except subprocess.TimeoutExpired as e:
            raise NaoAtualiza(DEMOROU) from e

    def _exigir_clone(self) -> None:
        if not (self.raiz / ".git").exists():
            raise NaoAtualiza(SEM_CLONE)

    def _buscar(self) -> None:
        if self._git("fetch", "--quiet", vezes=4).returncode != 0:
            raise NaoAtualiza(SEM_GITHUB)

    def mudancas_locais(self) -> list[str]:
        r = self._git("status", "--porcelain", "--untracked-files=no")
        return [linha[3:] for linha in r.stdout.splitlines() if linha.strip()]

    def novidades(self) -> Novidades:
        try:
            self._exigir_clone()
            self._buscar()
            log = self._git("log", "--format=%h%x1f%s%x1f%ad", "--date=format:%d/%m/%Y %H:%M", "HEAD..@{u}")
            if log.returncode != 0:
                raise NaoAtualiza("Esta pasta não segue um ramo do GitHub. Baixe o painel de novo pelo INSTALAR.bat.")
            commits = [Commit(*linha.split("\x1f", 2)) for linha in log.stdout.splitlines() if linha.strip()]
            return Novidades(bool(commits), commits, self.mudancas_locais())
        except NaoAtualiza as e:
            return Novidades(False, erro=e.mensagem)
        except OSError:
            return Novidades(False, erro=SEM_GITHUB)

    def aplicar(self) -> Aplicada:
        """Só avança. Mudança local ou commit feito só no PC: para e explica, sem mexer em nada."""
        self._exigir_clone()
        try:
            self._buscar()
        except NaoAtualiza as e:
            if e.mensagem == DEMOROU:
                raise
            # sem internet agora: aplica o que já foi buscado ao abrir a janela
        so_aqui = self._git("rev-list", "--count", "@{u}..HEAD").stdout.strip()
        if so_aqui not in ("", "0"):  # antes de tocar em qualquer arquivo
            raise NaoAtualiza(f"Este PC tem {so_aqui} commit(s) que não estão no GitHub, então a versão nova não pode "
                              "só avançar. Nada foi mudado. Peça ajuda ao Claude no projeto de desenvolvimento.")
        guardadas = self._guardar(mudadas) if (mudadas := self.mudancas_locais()) else None
        antes = self._git("rev-parse", "HEAD").stdout.strip()
        r = self._git("merge", "--ff-only", "@{u}")
        if r.returncode != 0:
            so_aqui = self._git("rev-list", "--count", "@{u}..HEAD").stdout.strip()
            if so_aqui not in ("", "0"):
                raise NaoAtualiza(f"Este PC tem {so_aqui} commit(s) que não estão no GitHub, então a versão nova não pode "
                                  "só avançar. Nada foi mudado. Peça ajuda ao Claude no Linux.")
            ultima = next((l for l in reversed(r.stderr.splitlines()) if l.strip()), "")
            guardou = f" A mudança feita neste PC está guardada em {guardadas}." if guardadas else ""
            raise NaoAtualiza(f"A atualização não pôde avançar e nada foi mudado. {ultima}{guardou}".strip())
        commits = int(self._git("rev-list", "--count", f"{antes}..HEAD").stdout.strip() or 0)
        estado = EstadoDoPainel(self.raiz)
        return Aplicada(commits, True, estado.precisa_ambiente(), estado.precisa_tela(), guardadas)

    @staticmethod
    def _caminhos(linhas: list[str]) -> list[str]:
        """Os arquivos das linhas do "git status --porcelain" (o renomeado vem como "antigo -> novo": os dois)."""
        caminhos = []
        for linha in linhas:
            for parte in linha.split(" -> "):
                parte = parte.strip()
                if len(parte) > 1 and parte[0] == parte[-1] == '"':
                    parte = parte[1:-1]
                caminhos.append(parte)
        return caminhos

    def _guardar(self, mudadas: list[str]) -> str:
        """Guarda a mudança feita neste PC (o .patch e a cópia de cada arquivo) e devolve os arquivos à versão do
        GitHub, para a atualização avançar. Devolve a pasta onde guardou."""
        if self.guardar_em is None:
            raise NaoAtualiza(f"Há arquivo do painel mudado neste PC: {', '.join(mudadas[:5])}. A atualização não foi "
                              "aplicada, para não perder essa mudança.")
        caminhos = self._caminhos(mudadas)
        destino = self.guardar_em / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        (destino / "arquivos").mkdir(parents=True, exist_ok=True)
        (destino / "mudancas.patch").write_text(self._git("diff", "HEAD", "--", *caminhos).stdout, encoding="utf-8")
        for nome in caminhos:
            if (origem := self.raiz / nome).is_file():
                (destino / "arquivos" / nome).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origem, destino / "arquivos" / nome)
        (destino / "LEIA-ME.txt").write_text(
            "Mudança feita neste PC nos arquivos do painel, guardada pelo botão Atualizar antes de trazer a versão nova:\n"
            + "".join(f"- {n}\n" for n in caminhos)
            + "\nO mudancas.patch tem a diferença; arquivos/ tem cada arquivo como estava. Para levar a mudança ao painel de\n"
              "verdade, peça no Claude Code do projeto de desenvolvimento.\n", encoding="utf-8")
        self._git("reset", "-q", "--", *caminhos)
        self._git("checkout", "-q", "--", *caminhos)
        if (restam := self.mudancas_locais()):
            raise NaoAtualiza(f"Guardei a mudança em {destino}, mas não consegui devolver ao original: {', '.join(restam[:5])}. "
                              "Nada foi atualizado.")
        return str(destino)
