"""Instalador do Windows: confere os programas, pergunta antes de instalar cada um, instala as skills e prepara o painel.

O INSTALAR.bat garante o Python 3.12 e chama este arquivo:

    python -m servidor.instalador

Rodar de novo só mostra o que falta. Nada é posto para abrir com o Windows.
"""
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable

from servidor.processos import WINDOWS
from servidor.programas import SEM_WINGET, JaInstalando, Programas, SemComoInstalar, Situacao

RAIZ = Path(__file__).resolve().parents[1]
CARIMBO = "carimbo-tavares.txt"  # o que já foi preparado: refaz só quando a origem mudar
# a mesma versão que gerou o tela/pnpm-lock.yaml; pelo npx, sem depender do corepack
PNPM = "pnpm@12.18.0"


def resumo(nomes: list[str]) -> str:
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


def hash_da_pasta(pasta: Path, ignorar: tuple[str, ...] = ()) -> str:
    h = hashlib.sha256()
    for arq in sorted(p for p in pasta.rglob("*") if p.is_file()):
        rel = arq.relative_to(pasta).as_posix()
        if rel.split("/")[0] in ignorar or arq.suffix == ".tsbuildinfo":
            continue
        h.update(rel.encode() + b"\0" + arq.read_bytes() + b"\0")
    return h.hexdigest()


def skill_em_dia(origem: Path, destino: Path) -> bool:
    """Cada arquivo da skill do painel está igual na pasta do Claude. Arquivo a mais lá não conta."""
    for arq in (p for p in origem.rglob("*") if p.is_file()):
        copia = destino / arq.relative_to(origem)
        if not copia.is_file() or copia.read_bytes() != arq.read_bytes():
            return False
    return True


def executar_de_verdade(comando: list[str], pasta: Path) -> int:
    """A saída vai direto para a janela do instalador."""
    try:
        return subprocess.run(comando, cwd=pasta).returncode
    except OSError as e:
        print(f"    Não consegui rodar {Path(comando[0]).name}: {e}", flush=True)
        return 1


def criar_atalho_no_windows(lnk: Path, alvo: Path, pasta: Path, icone: Path) -> None:
    """Atalho na Área de Trabalho. Os caminhos vão por variáveis de ambiente: acentos e espaços não quebram nada."""
    script = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:TAVARES_LNK); "
              "$s.TargetPath = $env:TAVARES_ALVO; $s.WorkingDirectory = $env:TAVARES_PASTA; "
              "$s.Description = 'Abre o painel Tavares Editor'; "
              "if ($env:TAVARES_ICONE) { $s.IconLocation = $env:TAVARES_ICONE }; $s.Save()")
    env = {**os.environ, "TAVARES_LNK": str(lnk), "TAVARES_ALVO": str(alvo), "TAVARES_PASTA": str(pasta),
           "TAVARES_ICONE": str(icone) if icone.exists() else ""}
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                   env=env, check=True, capture_output=True)


class Instalador:
    def __init__(self, raiz: Path = RAIZ, programas: Programas | None = None, perguntar: Callable[[str], str] = input,
                 escrever: Callable[[str], None] = print, executar: Callable[[list[str], Path], int] = executar_de_verdade,
                 pasta_skills: Path | None = None, area_de_trabalho: Path | None = None,
                 criar_atalho: Callable[[Path, Path, Path, Path], None] | None = None, python: str = sys.executable):
        self.raiz = raiz
        self.programas = programas or Programas()
        self.perguntar, self.escrever, self.executar = perguntar, escrever, executar
        self.pasta_skills = pasta_skills or Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "skills"
        if area_de_trabalho is None:
            from servidor.sistema import SistemaDoComputador
            area_de_trabalho = SistemaDoComputador().area_de_trabalho()
        self.area_de_trabalho = area_de_trabalho
        self.criar_atalho = criar_atalho if criar_atalho is not None else (criar_atalho_no_windows if WINDOWS else None)
        self.python = python

    def sim(self, pergunta: str) -> bool:
        while True:
            try:
                r = self.perguntar(f"{pergunta} (S/N) ").strip().lower()
            except EOFError:
                return False
            if r in ("s", "sim"):
                return True
            if r in ("n", "nao", "não"):
                return False
            self.escrever("  Responda S para sim ou N para não.")

    # --- programas ------------------------------------------------------------------------------------------

    def _linha(self, s: Situacao) -> str:
        p = s.programa
        if s.encontrado:
            return f"  ok     {p.nome:<20} {s.versao or 'encontrado'}"
        if s.aviso:
            return f"  falta  {p.nome:<20} {s.aviso}"
        if p.so_avisa:
            return f"  aviso  {p.nome:<20} não encontrado. {p.aviso}"
        return f"  falta  {p.nome:<20} ({p.para_que})"

    def etapa_programas(self) -> list[str]:
        """Devolve os nomes do que continua faltando."""
        self.escrever("")
        self.escrever("Programas")
        situacoes = self.programas.conferir_todos()
        for s in situacoes:
            self.escrever(self._linha(s))
        winget = self.programas.tem_winget()
        faltando = [s for s in situacoes if not s.encontrado and not s.programa.so_avisa]
        if faltando and not winget:
            self.escrever("")
            self.escrever(SEM_WINGET)
        continua_faltando = []
        for s in faltando:
            p = s.programa
            da_para = self.programas.pode_instalar(p)
            if not da_para or not self.sim(f"Instalar {p.nome} ({p.para_que}) {self.programas.como_instala(p)}, "
                                           "aceitando a licença do programa?"):
                if da_para:
                    self.escrever(f"  {p.nome}: pulado.")
                continua_faltando.append(p.nome)
                continue
            self.escrever(f"  Instalando {p.nome}. O Windows pode pedir permissão de administrador.")
            try:
                depois = self.programas.instalar(p.id, ao_linha=lambda l: self.escrever(f"    {l}"))
            except (SemComoInstalar, JaInstalando) as e:
                self.escrever(f"  {p.nome} não foi instalado: {e}")
                continua_faltando.append(p.nome)
                continue
            if depois.encontrado:
                self.escrever(f"  {p.nome} {depois.versao} instalado.")
            else:
                self.escrever(f"  {p.nome} não foi instalado. {self.programas.motivo_da_falha(p.id) or ''}".rstrip())
                continua_faltando.append(p.nome)
        return continua_faltando

    # --- skills ---------------------------------------------------------------------------------------------

    def etapa_skills(self) -> None:
        origem = self.raiz / "skills"
        if not origem.is_dir():
            return
        novas, mudaram = [], []
        for d in sorted(p for p in origem.iterdir() if p.is_dir()):
            destino = self.pasta_skills / d.name
            if not destino.exists():
                novas.append(d)
            elif not skill_em_dia(d, destino):
                mudaram.append(d)
        self.escrever("")
        self.escrever("Skills do Claude")
        if not novas and not mudaram:
            self.escrever(f"  ok     todas em {self.pasta_skills}")
            return
        partes = []
        if novas:
            partes.append(f"instalar {resumo([d.name for d in novas])}")
        if mudaram:
            partes.append(f"atualizar {resumo([d.name for d in mudaram])}, que mudaram no painel")
        if not self.sim(f"Skills: {' e '.join(partes)} na sua pasta do Claude ({self.pasta_skills})?"):
            self.escrever("  Skills puladas.")
            return
        for d in novas + mudaram:  # só as do painel: as outras skills da pasta ficam como estão
            shutil.copytree(d, self.pasta_skills / d.name, dirs_exist_ok=True)
        self.escrever("  Skills instaladas.")

    # --- painel ---------------------------------------------------------------------------------------------

    @property
    def python_do_painel(self) -> Path:
        return self.raiz / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")

    def _carimbo(self, arquivo: Path) -> str | None:
        return arquivo.read_text(encoding="utf-8").strip() if arquivo.exists() else None

    def etapa_painel(self) -> list[str]:
        """Devolve o que ficou por fazer."""
        self.escrever("")
        self.escrever("Painel")
        pendente: list[str] = []
        hash_deps = hashlib.sha256((self.raiz / "pyproject.toml").read_bytes()).hexdigest()
        carimbo_deps = self.raiz / ".venv" / CARIMBO
        tela = self.raiz / "tela"
        hash_tela = hash_da_pasta(tela, ignorar=("node_modules", "dist", CARIMBO))
        carimbo_tela = tela / CARIMBO
        precisa_ambiente = not self.python_do_painel.exists() or self._carimbo(carimbo_deps) != hash_deps
        precisa_tela = not (tela / "dist" / "index.html").exists() or self._carimbo(carimbo_tela) != hash_tela
        npx = self.programas.executavel("npx")
        if precisa_tela and not npx:
            self.escrever("  A tela precisa do Node.js para ser compilada. Instale o Node.js e rode o instalador de novo.")
            pendente.append("compilar a tela")
            precisa_tela = False

        oque = []
        if precisa_ambiente:
            oque.append("criar o ambiente Python e baixar as dependências (FastAPI, Uvicorn e Pillow)")
        if precisa_tela:
            oque.append("compilar a tela (baixa as bibliotecas dela pelo pnpm)")
        if not oque:
            self.escrever("  ok     ambiente Python e tela em dia")
        elif self.sim(f"Preparar o painel: {' e '.join(oque)}?"):
            if precisa_ambiente:
                ok = self.python_do_painel.exists() or self.executar([self.python, "-m", "venv", ".venv"], self.raiz) == 0
                ok = ok and self.executar([str(self.python_do_painel), "-m", "pip", "install", "--disable-pip-version-check",
                                           "-e", "."], self.raiz) == 0
                if ok:
                    carimbo_deps.write_text(hash_deps, encoding="utf-8")
                    self.escrever("  Ambiente Python pronto.")
                else:
                    self.escrever("  O ambiente Python não ficou pronto. Veja a mensagem acima e rode o instalador de novo.")
                    pendente.append("o ambiente Python")
            if precisa_tela:
                pnpm = PNPM
                ok = (self.executar([npx, "--yes", pnpm, "install", "--frozen-lockfile"], tela) == 0
                      and self.executar([npx, "--yes", pnpm, "run", "build"], tela) == 0)
                if ok:
                    carimbo_tela.write_text(hash_tela, encoding="utf-8")
                    self.escrever("  Tela compilada.")
                else:
                    self.escrever("  A tela não compilou. Veja a mensagem acima e rode o instalador de novo.")
                    pendente.append("compilar a tela")
        else:
            self.escrever("  Painel: pulado.")
            pendente += (["o ambiente Python"] if precisa_ambiente else []) + (["compilar a tela"] if precisa_tela else [])

        self._trava_do_git()
        self._atalho()
        return pendente

    def _trava_do_git(self) -> None:
        git = self.programas.executavel("git")
        if not (self.raiz / ".git").exists() or not git:
            return
        atual = subprocess.run([git, "config", "--get", "core.hooksPath"], cwd=self.raiz, capture_output=True, text=True)
        if atual.stdout.strip() == ".githooks":
            return
        if self.executar([git, "config", "core.hooksPath", ".githooks"], self.raiz) == 0:
            self.escrever("  Trava de segurança do Git ligada (procura chaves antes de cada commit).")

    def _atalho(self) -> None:
        lnk = self.area_de_trabalho / "Tavares Editor.lnk"
        if lnk.exists() or self.criar_atalho is None:
            return
        try:
            self.criar_atalho(lnk, self.raiz / "ABRIR_PAINEL.bat", self.raiz, self.raiz / "instalador" / "tavares.ico")
            self.escrever(f"  Atalho criado: {lnk}")
        except (OSError, subprocess.CalledProcessError) as e:
            self.escrever(f"  Não consegui criar o atalho ({e}). Abra pelo ABRIR_PAINEL.bat da pasta do painel.")

    # --- tudo -----------------------------------------------------------------------------------------------

    def rodar(self) -> int:
        self.escrever("Tavares Editor: instalador")
        self.escrever(f"Pasta do painel: {self.raiz}")
        faltam = self.etapa_programas()
        self.etapa_skills()
        pendente = self.etapa_painel()
        self.escrever("")
        self.escrever("Nada foi posto para abrir com o Windows.")
        if faltam:
            self.escrever(f"Falta: {resumo(faltam)}.")
        if pendente:
            self.escrever(f"O painel ainda não está pronto: falta {resumo(pendente)}.")
        if faltam or pendente:
            self.escrever("Rode o INSTALAR.bat de novo quando quiser. Os programas também aparecem na tela Programas do painel.")
            return 1
        self.escrever("Tudo pronto. Abra o painel pelo atalho Tavares Editor na Área de Trabalho.")
        return 0


def main() -> int:
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="replace")
    try:
        return Instalador().rodar()
    except KeyboardInterrupt:
        print("\nInstalador interrompido. Rode de novo: ele continua de onde parou.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
