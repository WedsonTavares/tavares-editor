"""Os programas de que o painel precisa: conferir a versão de cada um e instalar o que falta pelo winget.

Serve à tela Programas do painel e ao instalador (servidor/instalador.py). Usa só a biblioteca padrão, porque o
instalador roda antes de existir o ambiente Python do painel. Nada é instalado sem a confirmação do Wedson: na tela,
pelo diálogo; no instalador, pelo "(S/N)".
"""
import os
import re
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping

from servidor.processos import GRUPO_PROPRIO, WINDOWS, encerrar_arvore

SEM_JANELA = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {}

# Instalador de Aplicativo da Microsoft, que traz o winget (Windows 10 e 11).
LINK_DO_WINGET = "https://apps.microsoft.com/detail/9NBLGGH4NNS1"
SEM_WINGET = ("Este PC está sem o winget. Instale o Instalador de Aplicativo da Microsoft "
              f"({LINK_DO_WINGET}) e confira de novo.")


@dataclass(frozen=True)
class Programa:
    id: str
    nome: str
    para_que: str
    comandos: tuple[tuple[str, ...], ...] = ()  # candidatos, na ordem; "{VAR}" vem do ambiente
    versao: str = ""                            # expressão com um grupo: a versão na saída do comando
    winget: str | None = None
    oficial: tuple[str, ...] | None = None      # argumentos do PowerShell para o instalador oficial
    pastas: tuple[str, ...] = ()                # para o que não tem comando de versão (VoiceStudio)
    so_avisa: bool = False
    aviso: str = ""
    junto_no_windows: str | None = None          # arquivo que tem de estar ao lado do executável (o Git Bash do Git)
    sem_o_junto: str = ""


CATALOGO: tuple[Programa, ...] = (
    Programa("python", "Python 3.12", "roda o servidor e os motores",
             (("{LOCALAPPDATA}/Programs/Python/Python312/python.exe", "--version"),
              ("{ProgramFiles}/Python312/python.exe", "--version"),
              ("py", "-3.12", "--version"), ("python3.12", "--version")),
             r"Python (3\.12\.\d+)", winget="Python.Python.3.12"),
    Programa("ffmpeg", "FFmpeg", "monta e confere os vídeos", (("ffmpeg", "-version"),),
             r"ffmpeg version n?(\d[\w.]*)", winget="Gyan.FFmpeg"),
    Programa("node", "Node.js", "compila a tela", (("node", "--version"),), r"v(\d+\.\d+\.\d+)", winget="OpenJS.NodeJS.LTS"),
    Programa("git", "Git (com Git Bash)", "traz as atualizações do GitHub; o Claude Code usa o Git Bash",
             (("git", "--version"),), r"git version (\d+\.\d+\.\d+)", winget="Git.Git",
             junto_no_windows="../bin/bash.exe",
             sem_o_junto="Falta o Git Bash, que vem com o Git para Windows e o Claude Code usa. Reinstale o Git."),
    Programa("ytdlp", "yt-dlp", "busca vídeos e canais na mineração e a legenda do original que o roteiro segue", (("yt-dlp", "--version"),),
             r"(\d{4}\.\d{2}\.\d{2}(?:\.\d+)?)", winget="yt-dlp.yt-dlp"),
    Programa("deno", "Deno", "o yt-dlp precisa dele para ler o YouTube", (("deno", "--version"),),
             r"deno (\d+\.\d+\.\d+)", winget="DenoLand.Deno"),
    Programa("claude", "Claude Code", "escreve roteiros, projetos e pacotes",
             (("{USERPROFILE}/.local/bin/claude.exe", "--version"), ("claude", "--version")),
             r"(\d+\.\d+\.\d+) \(Claude Code\)", winget="Anthropic.ClaudeCode",
             oficial=("-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "irm https://claude.ai/install.ps1 | iex")),
    Programa("voicestudio", "VoiceStudio", "narra com a sua voz", pastas=("{APPDATA}/OmniVoice",), so_avisa=True,
             aviso="O VoiceStudio tem instalação própria: instale e abra por conta própria. O painel usa a API local dele."),
)
POR_ID = {p.id: p for p in CATALOGO}


@dataclass
class Situacao:
    programa: Programa
    versao: str | None
    encontrado: bool
    aviso: str | None = None  # achou, mas falta uma parte (o Git sem o Git Bash)

    @property
    def id(self) -> str:
        return self.programa.id


class SemComoInstalar(Exception):
    pass


class JaInstalando(Exception):
    """Outra instalação está rodando; a mensagem é o nome do programa."""


def caminho_do_windows(atual: str) -> str:
    """O PATH como um terminal novo veria: o que o winget acabou de pôr fica visível sem reiniciar o painel."""
    if not WINDOWS:
        return atual
    import winreg

    partes: list[str] = []
    for raiz, chave in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                        (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(raiz, chave) as k:
                valor, _ = winreg.QueryValueEx(k, "Path")
                partes += os.path.expandvars(valor).split(os.pathsep)
        except OSError:
            pass
    partes.append(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links"))
    partes += atual.split(os.pathsep)
    vistos, juntas = set(), []
    for p in partes:
        if p and p.lower() not in vistos:
            vistos.add(p.lower())
            juntas.append(p)
    return os.pathsep.join(juntas)


@dataclass
class Instalacao:
    """A instalação em andamento (uma por vez: o winget não gosta de duas) ou a última que rodou."""
    programa_id: str | None = None
    rodando: bool = False
    log: list[str] = field(default_factory=list)
    resultado: dict[str, str] = field(default_factory=dict)  # programa -> mensagem da última tentativa que falhou


class Programas:
    def __init__(self, ambiente: Mapping[str, str] | None = None, catalogo: tuple[Programa, ...] = CATALOGO):
        # no painel e no instalador é o próprio os.environ: o PATH atualizado vale para os motores e o Claude depois
        self.ambiente = os.environ if ambiente is None else dict(ambiente)
        self.catalogo = catalogo
        self._por_id = {p.id: p for p in catalogo}
        self.instalacao = Instalacao()
        self._trava = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._parado = False

    # --- conferir -------------------------------------------------------------------------------------------

    def _expandir(self, texto: str) -> str | None:
        try:
            return texto.format_map(self.ambiente)
        except KeyError:  # a variável não existe neste PC (ex.: LOCALAPPDATA fora do Windows)
            return None

    def executavel(self, nome: str) -> str | None:
        if "/" in nome or "\\" in nome:
            return nome if Path(nome).is_file() else None
        return shutil.which(nome, path=self.ambiente.get("PATH", ""))

    def _versao(self, p: Programa) -> tuple[bool, str | None, str | None]:
        for pasta in p.pastas:
            caminho = self._expandir(pasta)
            if caminho and Path(caminho).is_dir():
                return True, None, None
        for comando in p.comandos:
            primeiro = self._expandir(comando[0])
            exe = primeiro and self.executavel(primeiro)
            if not exe:
                continue
            try:
                r = subprocess.run([exe, *comando[1:]], capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", timeout=30, **SEM_JANELA)
            except (OSError, subprocess.SubprocessError):
                continue
            achou = re.search(p.versao, (r.stdout or "") + (r.stderr or ""))
            if achou:
                if WINDOWS and p.junto_no_windows and not (Path(exe).parent / p.junto_no_windows).resolve().exists():
                    return False, achou.group(1), p.sem_o_junto
                return True, achou.group(1), None
        return False, None, None

    def conferir(self, programa_id: str) -> Situacao:
        p = self._por_id[programa_id]
        encontrado, versao, aviso = self._versao(p)
        return Situacao(p, versao, encontrado, aviso)

    def programa(self, programa_id: str) -> Programa | None:
        return self._por_id.get(programa_id)

    def conferir_todos(self) -> list[Situacao]:
        with ThreadPoolExecutor(max_workers=len(self.catalogo)) as ex:  # cada --version leva até 1 s
            return list(ex.map(lambda p: self.conferir(p.id), self.catalogo))

    def tem_winget(self) -> bool:
        return self.executavel("winget") is not None

    def pode_instalar(self, p: Programa) -> bool:
        """Dá para instalar daqui: pelo winget ou, para quem tem, pelo instalador oficial (no PowerShell)."""
        if p.so_avisa:
            return False
        return (p.winget is not None and self.tem_winget()) or (p.oficial is not None and self.executavel("powershell") is not None)

    @staticmethod
    def como_instala(p: Programa) -> str:
        """O que a confirmação mostra: você confirma exatamente o que vai rodar."""
        if p.oficial:
            url = next((x.split()[1] for x in p.oficial if x.startswith("irm ")), "")
            return f"pelo winget ou, se o winget não tiver o pacote, pelo instalador oficial ({url})"
        return "pelo winget"

    def motivo_da_falha(self, programa_id: str) -> str | None:
        return self.instalacao.resultado.get(programa_id)

    # --- instalar -------------------------------------------------------------------------------------------

    def comando_de_instalacao(self, p: Programa) -> list[str]:
        winget = self.executavel("winget")
        if p.winget and winget and (p.oficial is None or self._tem_no_winget(winget, p.winget)):
            return [winget, "install", "--id", p.winget, "--exact", "--source", "winget",
                    "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"]
        if p.oficial:
            powershell = self.executavel("powershell")
            if powershell:
                return [powershell, *p.oficial]
        raise SemComoInstalar(SEM_WINGET)

    def _tem_no_winget(self, winget: str, pacote: str) -> bool:
        try:
            r = subprocess.run([winget, "show", "--id", pacote, "--exact", "--source", "winget",
                                "--accept-source-agreements", "--disable-interactivity"],
                               capture_output=True, timeout=120, **SEM_JANELA)
        except (OSError, subprocess.SubprocessError):
            return False
        return r.returncode == 0

    def reservar(self, programa_id: str) -> None:
        """Marca a instalação como em andamento. Uma por vez: o winget não gosta de duas."""
        with self._trava:
            if self.instalacao.rodando:
                raise JaInstalando(self._por_id[self.instalacao.programa_id].nome)
            self._parado = False
            self.instalacao = Instalacao(programa_id, True, [], self.instalacao.resultado)

    def instalar(self, programa_id: str, ao_linha: Callable[[str], None] = lambda _l: None) -> Situacao:
        """Instala e confere de novo. Quem chama já confirmou com o Wedson."""
        self.reservar(programa_id)
        return self.instalar_reservado(programa_id, ao_linha)

    def instalar_reservado(self, programa_id: str, ao_linha: Callable[[str], None] = lambda _l: None) -> Situacao:
        p = self._por_id[programa_id]
        try:
            comando = self.comando_de_instalacao(p)
            codigo = self._rodar(comando, ao_linha)
            self.ambiente["PATH"] = caminho_do_windows(self.ambiente.get("PATH", ""))
            situacao = self.conferir(programa_id)
            if situacao.encontrado:
                self.instalacao.resultado.pop(programa_id, None)
            else:
                ultima = next((l for l in reversed(self.instalacao.log) if l.strip()), "")
                motivo = "a instalação foi interrompida" if self._parado else f"o instalador terminou com o código {codigo}"
                self.instalacao.resultado[programa_id] = f"Não deu certo: {motivo}. {ultima}".strip()
            return situacao
        except SemComoInstalar as e:
            self.instalacao.resultado[programa_id] = str(e)
            raise
        except Exception as e:
            self.instalacao.resultado[programa_id] = f"Não deu certo: {e}"
            raise
        finally:
            self._proc = None
            self.instalacao.rodando = False

    def _rodar(self, comando: list[str], ao_linha: Callable[[str], None]) -> int:
        proc = self._proc = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                             encoding="utf-8", errors="replace", **GRUPO_PROPRIO)
        if self._parado:
            encerrar_arvore(proc)
        for bruta in proc.stdout:
            linha = bruta.rstrip("\n").split("\r")[-1].rstrip()  # barra de progresso do winget: fica o último quadro
            if linha:
                self.instalacao.log.append(linha)
                del self.instalacao.log[:-200]
                ao_linha(linha)
        return proc.wait()

    def parar(self) -> None:
        """Painel fechando: nada fica rodando, nem a instalação."""
        self._parado = True
        proc = self._proc
        if proc is not None:
            encerrar_arvore(proc)
