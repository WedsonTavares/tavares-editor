"""Executor do Claude Code: roda `claude -p` na pasta da etapa e acompanha o que ele faz.

Nunca usa o modo que pula permissões: cada etapa diz quais ferramentas libera, e as edições ficam
restritas à pasta da etapa (mais as pastas extras de leitura, como a do canal).
"""
import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable


@dataclass
class PedidoClaude:
    pasta: Path                  # onde o Claude trabalha (cwd)
    texto: str                   # o pedido
    ferramentas: list[str]       # liberadas para esta etapa
    pastas_extras: list[Path] = field(default_factory=list)  # leitura fora da pasta (contexto do canal)
    sessao: str | None = None    # retoma esta sessão
    config_dir: Path | None = None  # conta do Claude (tarefa 06)


@dataclass
class ResultadoClaude:
    ok: bool
    sessao: str | None = None
    mensagem: str = ""


class ClaudeNaoInstalado(Exception):
    mensagem = "O Claude Code não está instalado. Rode o instalador do Tavares Editor."


def _resumo(evento: dict) -> str | None:
    """Uma linha legível para o log a partir de um evento do fluxo JSON."""
    if evento.get("type") == "assistant":
        partes = []
        for bloco in evento.get("message", {}).get("content", []):
            if bloco.get("type") == "text" and bloco.get("text", "").strip():
                partes.append(bloco["text"].strip().splitlines()[0][:200])
            elif bloco.get("type") == "tool_use":
                alvo = bloco.get("input", {}).get("file_path") or bloco.get("input", {}).get("pattern") or ""
                partes.append(f"[{bloco.get('name')}] {alvo}".strip())
        return " · ".join(partes) or None
    return None


class ExecutorClaude:
    def __init__(self, executavel: str | None = None):
        self.executavel = executavel
        self._proc: subprocess.Popen | None = None

    def parar(self) -> None:
        """Painel fechando: o Claude não pode continuar rodando escondido."""
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()

    def rodar(self, pedido: PedidoClaude, ao_evento: Callable[[str], None]) -> ResultadoClaude:
        exe = self.executavel or shutil.which("claude")
        if not exe:
            raise ClaudeNaoInstalado()
        cmd = [exe, "-p", "--output-format", "stream-json", "--verbose",
               "--permission-mode", "acceptEdits", "--allowedTools", ",".join(pedido.ferramentas)]
        for extra in pedido.pastas_extras:
            cmd += ["--add-dir", str(extra)]
        if pedido.sessao:
            cmd += ["--resume", pedido.sessao]
        env = dict(os.environ)
        if pedido.config_dir:
            env["CLAUDE_CONFIG_DIR"] = str(pedido.config_dir)
        proc = self._proc = subprocess.Popen(cmd, cwd=pedido.pasta, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        proc.stdin.write(pedido.texto)  # o pedido vai pela entrada padrão: sem limite de linha de comando
        proc.stdin.close()
        sessao, resultado = pedido.sessao, None
        for linha in proc.stdout:
            linha = linha.strip()
            if not linha:
                continue
            try:
                evento = json.loads(linha)
            except ValueError:
                ao_evento(linha[:300])
                continue
            sessao = evento.get("session_id") or sessao
            if evento.get("type") == "result":
                resultado = evento
            elif (texto := _resumo(evento)):
                ao_evento(texto)
        proc.wait()
        if resultado is None:
            return ResultadoClaude(ok=False, sessao=sessao, mensagem=f"O Claude saiu sem terminar (código {proc.returncode}).")
        if resultado.get("is_error"):
            return ResultadoClaude(ok=False, sessao=sessao, mensagem=str(resultado.get("result") or "O Claude terminou com erro.")[:500])
        return ResultadoClaude(ok=True, sessao=sessao)
