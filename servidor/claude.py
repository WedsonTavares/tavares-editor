"""Executor do Claude Code: roda `claude -p` na pasta da etapa e acompanha o que ele faz.

Nunca usa o modo que pula permissões: cada etapa diz quais ferramentas libera, e as edições ficam
restritas à pasta da etapa (mais as pastas extras de leitura, como a do canal).
"""
import json
import os
import platform
import re
import signal
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timedelta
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
    limite: bool = False                # a conta bateu no limite de uso
    renova_em: datetime | None = None   # quando a conta libera, se o Claude disse


LIMITE = re.compile(r"usage limit|limit reached|hit your limit|rate.?limit", re.IGNORECASE)
RENOVA = re.compile(r"resets? (?:([A-Z][a-z]{2}) (\d{1,2}), )?(\d{1,2})(?::(\d{2}))?\s*([ap]m)", re.IGNORECASE)
MESES = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def ler_limite(texto: str, agora: datetime | None = None) -> tuple[bool, datetime | None]:
    """Reconhece a mensagem de limite do Claude Code e o horário de renovação.

    Formatos conhecidos: "5-hour limit reached ∙ resets 3pm", "Weekly limit reached ∙ resets Oct 9, 7am",
    "You've hit your limit · resets 3pm (America/Sao_Paulo)" e "Claude AI usage limit reached|1736553600".
    Mesma leitura do contas.py do Wedson no Linux.
    """
    if not texto or not LIMITE.search(texto):
        return False, None
    agora = agora or datetime.now()
    if (m := re.search(r"\|(\d{10})\b", texto)):
        return True, datetime.fromtimestamp(int(m.group(1)))
    if not (m := RENOVA.search(texto)):
        return True, None
    mes, dia, hora, minuto, ampm = m.groups()
    hora = int(hora) % 12 + (12 if ampm.lower() == "pm" else 0)
    quando = agora.replace(hour=hora, minute=int(minuto or 0), second=0, microsecond=0)
    if mes and mes.lower() in MESES:
        quando = quando.replace(month=MESES[mes.lower()], day=int(dia))
        if quando < agora:
            quando = quando.replace(year=quando.year + 1)
    elif quando <= agora:
        quando += timedelta(days=1)
    return True, quando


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


def _texto_do_evento(evento: dict) -> str:
    return " ".join(b.get("text", "") for b in evento.get("message", {}).get("content", []) if b.get("type") == "text")


WINDOWS = platform.system() == "Windows"


def _encerrar_arvore(proc: subprocess.Popen) -> None:
    """Encerra o Claude e tudo o que ele abriu (comandos, servidores MCP), sem deixar processo órfão."""
    if proc.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        proc.wait(5)
    except subprocess.TimeoutExpired:
        if not WINDOWS:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
        proc.kill()


class ExecutorClaude:
    def __init__(self, executavel: str | None = None):
        self.executavel = executavel
        self._proc: subprocess.Popen | None = None
        self._parado = False

    def parar(self) -> None:
        """Painel fechando: o Claude não pode continuar rodando escondido, nem começar outro depois."""
        self._parado = True
        if self._proc:
            _encerrar_arvore(self._proc)

    def rodar(self, pedido: PedidoClaude, ao_evento: Callable[[str], None]) -> ResultadoClaude:
        if self._parado:
            return ResultadoClaude(ok=False, mensagem="O painel está fechando.")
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
        grupo = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True})
        proc = self._proc = subprocess.Popen(cmd, cwd=pedido.pasta, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                             stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", **grupo)
        try:
            return self._acompanhar(proc, pedido, ao_evento)
        finally:
            _encerrar_arvore(proc)  # se algo der errado no meio (até no log), o Claude não fica órfão
            self._proc = None

    def _acompanhar(self, proc: subprocess.Popen, pedido: PedidoClaude, ao_evento) -> ResultadoClaude:
        proc.stdin.write(pedido.texto)  # o pedido vai pela entrada padrão: sem limite de linha de comando
        proc.stdin.close()
        sessao, resultado, aviso_de_limite = pedido.sessao, None, None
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
            if evento.get("error") == "rate_limit" and aviso_de_limite is None:
                aviso_de_limite = _texto_do_evento(evento) or "limit reached"
            if evento.get("type") == "result":
                resultado = evento
            elif (texto := _resumo(evento)):
                ao_evento(texto)
        proc.wait()
        texto_final = str((resultado or {}).get("result") or "")
        limite, renova = ler_limite(aviso_de_limite or texto_final)
        if limite:
            return ResultadoClaude(ok=False, sessao=sessao, mensagem=(aviso_de_limite or texto_final)[:300],
                                   limite=True, renova_em=renova)
        if resultado is None:
            return ResultadoClaude(ok=False, sessao=sessao, mensagem=f"O Claude saiu sem terminar (código {proc.returncode}).")
        if resultado.get("is_error"):
            return ResultadoClaude(ok=False, sessao=sessao, mensagem=str(resultado.get("result") or "O Claude terminou com erro.")[:500])
        return ResultadoClaude(ok=True, sessao=sessao)
