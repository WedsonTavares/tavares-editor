"""Executor dos motores de vídeo: roda o motor como processo à parte e lê o progresso ("@@ {json}").

Os motores e o formato dos eventos estão em motores/README.md.
"""
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from servidor.processos import GRUPO_PROPRIO, encerrar_arvore

RAIZ = Path(__file__).resolve().parents[1]
MOTORES = {
    "mapa": RAIZ / "motores" / "mapa" / "mapa_shorts.py",
    "documentario": RAIZ / "motores" / "documentario" / "montar_video.py",
}


@dataclass
class ResultadoMotor:
    ok: bool
    mensagem: str = ""
    final: dict | None = None  # o evento "pronto" (arquivo, duração...)


class ExecutorDeMotor:
    def __init__(self):
        self._proc: subprocess.Popen | None = None
        self._parado = False

    def parar(self) -> None:
        """Painel fechando: o motor (e o FFmpeg que ele abriu) param na hora."""
        self._parado = True
        if self._proc:
            encerrar_arvore(self._proc)

    def rodar(self, motor: str, pasta: Path, args: list[str], ao_progresso: Callable[[dict], None]) -> ResultadoMotor:
        if self._parado:
            return ResultadoMotor(ok=False, mensagem="O painel está fechando.")
        cmd = [sys.executable, str(MOTORES[motor]), str(pasta), *args, "--progresso-json"]
        proc = self._proc = subprocess.Popen(cmd, cwd=pasta, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                             encoding="utf-8", errors="replace", **GRUPO_PROPRIO)
        ultimo: dict | None = None
        try:
            for linha in proc.stdout:
                linha = linha.rstrip()
                if linha.startswith("@@ "):
                    try:
                        ultimo = json.loads(linha[3:])
                    except ValueError:
                        continue
                    ao_progresso(ultimo)
                elif linha:
                    ao_progresso({"fase": "log", "mensagem": linha[:300]})
            proc.wait()
        finally:
            encerrar_arvore(proc)
            self._proc = None
        if ultimo and ultimo.get("fase") == "erro":
            return ResultadoMotor(ok=False, mensagem=ultimo.get("mensagem", "O motor parou com erro."))
        if proc.returncode != 0 or not ultimo or ultimo.get("fase") != "pronto":
            return ResultadoMotor(ok=False, mensagem=f"O motor parou sem terminar (código {proc.returncode}). Veja o log.")
        return ResultadoMotor(ok=True, final=ultimo)
