"""Executor dos motores de vídeo: roda o motor como processo à parte e lê o progresso ("@@ {json}").

Os motores e o formato dos eventos estão em motores/README.md.
"""
import json
import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from servidor.processos import GRUPO_PROPRIO, encerrar_arvore

RAIZ = Path(__file__).resolve().parents[1]
MOTORES = {
    "mapa": RAIZ / "motores" / "mapa" / "mapa_shorts.py",
    "documentario": RAIZ / "motores" / "documentario" / "montar_video.py",
    "edicao": RAIZ / "motores" / "edicao" / "editar_material.py",  # tarefa 23: o meu material
    "juntar": RAIZ / "motores" / "mapa" / "juntar.py",  # tarefa 100e: a junção dos takes do vídeo longo
}


@dataclass
class ResultadoMotor:
    ok: bool
    mensagem: str = ""
    final: dict | None = None  # o evento "pronto" (arquivo, duração...)


class ExecutorDeMotor:
    def __init__(self, motores: dict[str, Path] | None = None, inatividade_s: float = 900):
        self._motores = motores or MOTORES
        self._inatividade_s = inatividade_s  # sem nenhuma linha por esse tempo, o motor travou: é encerrado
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
        cmd = [sys.executable, str(self._motores[motor]), str(pasta), *args, "--progresso-json"]
        # 11/11: o motor escreve em UTF-8, que é como o painel lê. Sem isso, no Windows a saída por cano usava o cp1252, e o
        # caminho com emoji ("a pé 🚶🌍") derrubava o motor no fim do quadro-chave (e os acentos chegavam trocados)
        ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
        proc = self._proc = subprocess.Popen(cmd, cwd=pasta, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                             encoding="utf-8", errors="replace", env=ambiente, **GRUPO_PROPRIO)
        ultimo: dict | None = None
        sinal = {"em": time.monotonic(), "travou": False}

        def vigiar():
            while proc.poll() is None:
                if time.monotonic() - sinal["em"] > self._inatividade_s:
                    sinal["travou"] = True
                    encerrar_arvore(proc)
                    return
                time.sleep(min(1.0, self._inatividade_s / 4))

        threading.Thread(target=vigiar, name="vigia-do-motor", daemon=True).start()
        try:
            for linha in proc.stdout:
                sinal["em"] = time.monotonic()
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
        if sinal["travou"]:
            return ResultadoMotor(ok=False, mensagem=f"O motor ficou {self._inatividade_s / 60:.0f} min sem responder e foi parado. Rode de novo (ele continua de onde parou).")
        if ultimo and ultimo.get("fase") == "erro":
            return ResultadoMotor(ok=False, mensagem=ultimo.get("mensagem", "O motor parou com erro."))
        if proc.returncode != 0 or not ultimo or ultimo.get("fase") != "pronto":
            return ResultadoMotor(ok=False, mensagem=f"O motor parou sem terminar (código {proc.returncode}). Veja o log.")
        return ResultadoMotor(ok=True, final=ultimo)
