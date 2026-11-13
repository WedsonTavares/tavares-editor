"""Executor do Claude Code: roda `claude -p` na pasta da etapa e acompanha o que ele faz.

Nunca usa o modo que pula permissões: cada etapa diz quais ferramentas libera, e as edições ficam
restritas à pasta da etapa (mais as pastas extras de leitura, como a do canal).
"""
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from servidor.processos import GRUPO_PROPRIO, encerrar_arvore
from pathlib import Path
from typing import Callable


# Tarefa 66 (pedido do Wedson em 11/11: "use sempre o Opus 5.5"): sem isso, cada conta usava o padrão dela (uma etapa saiu
# no Sonnet) e o esforço era o médio. O modelo vai em toda chamada, sem cair para outro; o esforço é o da etapa.
MODELO = "claude-opus-5-5"
NOME_DO_MODELO = "Opus 5.5"
ESFORCO_PADRAO = "medium"


@dataclass
class PedidoClaude:
    pasta: Path                  # onde o Claude trabalha (cwd)
    texto: str                   # o pedido
    ferramentas: list[str]       # liberadas para esta etapa
    pastas_extras: list[Path] = field(default_factory=list)  # leitura fora da pasta (contexto do canal)
    sessao: str | None = None    # retoma esta sessão
    config_dir: Path | None = None  # conta do Claude (tarefa 06)
    so_leitura: bool = False     # a Conversa (tarefa 26): o Claude só lê, nada de escrever, editar ou rodar comandos
    modelo: str = MODELO         # tarefa 66
    esforco: str | None = None   # tarefa 66: low, medium, high, xhigh ou max (None: o da etapa que está rodando, ou o médio)
    # 12/11 (pedido do Wedson: "fechar sem querer ou queda de energia"): chamado com o número da conversa assim que o Claude
    # Code o informa, para a etapa anotar e, se o painel cair no meio, continuar a mesma conversa na próxima abertura
    ao_sessao: Callable[[str], None] | None = None


PROIBIDAS_NA_LEITURA = ("Write", "Edit", "MultiEdit", "NotebookEdit", "Bash", "PowerShell")
# tarefa 49: a etapa sem terminal nem vê o Bash e o PowerShell (antes, o Claude tentava gerar arquivo por script, era barrado
# e a etapa falhava), e recebe o aviso de como trabalhar sem eles
TERMINAL = ("Bash", "PowerShell")
AVISO_DAS_ETAPAS = ("Esta é uma etapa automática do painel Tavares Editor: não há terminal (nem Bash, nem PowerShell) e ninguém "
                    "para aprovar pedidos. Trabalhe só com as ferramentas liberadas: crie e reescreva arquivos com Write, mude "
                    "trechos com Edit (inclusive para acrescentar ao CONTEXTO.md) e nunca gere arquivo por script. Não mexa em "
                    "nada fora da pasta desta etapa, nem no painel (o código dele, as contas e as permissões).")


@dataclass
class ResultadoClaude:
    ok: bool
    sessao: str | None = None
    mensagem: str = ""
    limite: bool = False                # a conta bateu no limite de uso
    renova_em: datetime | None = None   # quando a conta libera, se o Claude disse
    texto: str = ""                     # a resposta final do Claude (a Conversa mostra)
    skills: list[str] | None = None     # tarefa 49: as skills que o Claude carregou (None: o executor não sabe dizer)
    modelo: str | None = None           # tarefa 66: o modelo que respondeu de fato (None: o executor não sabe dizer)
    uso: dict | None = None             # 12/11: tokens, custo equivalente, duração e voltas (None: o Claude não informou)


# "You've hit your weekly limit", "hit your session limit", "5-hour limit reached", "usage limit", "rate_limit"
LIMITE = re.compile(r"usage limit|limit reached|hit your (?:[\w-]+ )?limit|rate.?limit|(?:weekly|session|daily|5-hour) limit",
                    re.IGNORECASE)
FUSO = re.compile(r"\(([A-Za-z]+(?:/[A-Za-z_+\-]+)+)\)")
RENOVA = re.compile(r"resets? (?:([A-Z][a-z]{2}) (\d{1,2}), )?(\d{1,2})(?::(\d{2}))?\s*([ap]m)", re.IGNORECASE)
MESES = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def renovacao(texto: str, agora: datetime | None = None) -> datetime | None:
    """Quando o limite renova, no horário deste PC. "resets 3pm", "resets Oct 9, 7am", "|1736553600" e, com o fuso que o
    Claude manda, "resets Nov 13, 7am (America/Sao_Paulo)"."""
    if (m := re.search(r"\|(\d{10})\b", texto)):
        return datetime.fromtimestamp(int(m.group(1)))
    if not (m := RENOVA.search(texto)):
        return None
    fuso = None
    if agora is None and (f := FUSO.search(texto)):
        try:
            from zoneinfo import ZoneInfo
            fuso = ZoneInfo(f.group(1))
        except (ValueError, KeyError, OSError, ImportError):
            fuso = None
    base = datetime.now(fuso) if fuso else (agora or datetime.now())
    mes, dia, hora, minuto, ampm = m.groups()
    hora = int(hora) % 12 + (12 if ampm.lower() == "pm" else 0)
    quando = base.replace(hour=hora, minute=int(minuto or 0), second=0, microsecond=0)
    if mes and mes.lower() in MESES:
        quando = quando.replace(month=MESES[mes.lower()], day=int(dia))
        if quando < base:
            quando = quando.replace(year=quando.year + 1)
    elif quando <= base:
        quando += timedelta(days=1)
    return quando.astimezone().replace(tzinfo=None) if fuso else quando


def ler_limite(texto: str, agora: datetime | None = None) -> tuple[bool, datetime | None]:
    """Reconhece a mensagem de limite do Claude Code e o horário de renovação.

    Formatos conhecidos: "5-hour limit reached ∙ resets 3pm", "Weekly limit reached ∙ resets Oct 9, 7am",
    "You've hit your limit · resets 3pm (America/Sao_Paulo)", "You've hit your weekly limit · resets Nov 13, 7am
    (America/Sao_Paulo)" e "Claude AI usage limit reached|1736553600". Mesma leitura do contas.py do Wedson no Linux.
    """
    if not texto or not LIMITE.search(texto):
        return False, None
    return True, renovacao(texto, agora)


class ClaudeNaoInstalado(Exception):
    mensagem = "O Claude Code não está instalado. Rode o instalador do Tavares Editor."


_ALVOS = ("file_path", "pattern", "query", "url", "skill", "path", "command")


def _resumo(evento: dict) -> str | None:
    """O que o Claude disse e fez, legível, para o log (e para o Acompanhar ao vivo): o texto inteiro e, de cada
    ferramenta, o alvo (arquivo, busca, página, skill)."""
    if evento.get("type") == "assistant":
        partes = []
        for bloco in evento.get("message", {}).get("content", []):
            if bloco.get("type") == "text" and bloco.get("text", "").strip():
                partes.append(bloco["text"].strip()[:1500])
            elif bloco.get("type") == "tool_use":
                entrada = bloco.get("input", {})
                alvo = next((str(entrada[k]) for k in _ALVOS if entrada.get(k)), "")
                partes.append(f"[{bloco.get('name')}] {alvo[:300]}".strip())
        return " · ".join(partes) or None
    return None


def _skills(evento: dict) -> list[str]:
    """As skills que o Claude carregou neste evento ("humanizer", ou "plugin:humanizer")."""
    if evento.get("type") != "assistant":
        return []
    return [str(b["input"]["skill"]) for b in evento.get("message", {}).get("content", [])
            if b.get("type") == "tool_use" and b.get("name") == "Skill" and (b.get("input") or {}).get("skill")]


def usou_a_skill(skills: list[str] | None, nome: str) -> bool:
    return any(s.split(":")[-1] == nome for s in skills or [])


def _modelo(evento: dict) -> str | None:
    """Tarefa 66: o modelo que o Claude informa (no início e em cada resposta); a mensagem interna ("<synthetic>") não conta."""
    if evento.get("type") == "assistant":
        modelo = (evento.get("message") or {}).get("model")
    else:
        modelo = evento.get("model") if evento.get("type") == "system" else None
    return modelo if isinstance(modelo, str) and modelo and not modelo.startswith("<") else None


def comando(exe: str, pedido: PedidoClaude) -> list[str]:
    """A linha de comando do `claude -p` para o pedido: sempre com o modelo e o esforço (tarefa 66)."""
    cmd = [exe, "-p", "--output-format", "stream-json", "--verbose", "--model", pedido.modelo,
           "--effort", pedido.esforco or ESFORCO_PADRAO,
           "--permission-mode", "default" if pedido.so_leitura else "acceptEdits",
           "--allowedTools", ",".join(pedido.ferramentas)]
    if pedido.so_leitura:
        cmd += ["--disallowedTools", ",".join(PROIBIDAS_NA_LEITURA)]
    elif (sem_terminal := [t for t in TERMINAL if t not in pedido.ferramentas]):
        cmd += ["--disallowedTools", ",".join(sem_terminal), "--append-system-prompt", AVISO_DAS_ETAPAS]
    for extra in pedido.pastas_extras:
        cmd += ["--add-dir", str(extra)]
    if pedido.sessao:
        cmd += ["--resume", pedido.sessao]
    return cmd


def uso_do_resultado(resultado: dict | None) -> dict | None:
    """12/11 (pedido do Wedson: "precificar cada vídeo x retorno"): o que o Claude Code informa no evento final
    ("result"): os tokens de entrada, os do cache (criados e lidos) e os de saída, o custo equivalente em dólar pela tabela
    da API (na assinatura não se paga por token, mas é a medida que dá para comparar), a duração e as voltas. None se a
    versão do Claude Code não informar."""
    if not resultado:
        return None
    try:
        u = resultado.get("usage") or {}
        uso = {"entrada": int(u.get("input_tokens") or 0), "cache_criado": int(u.get("cache_creation_input_tokens") or 0),
               "cache_lido": int(u.get("cache_read_input_tokens") or 0), "saida": int(u.get("output_tokens") or 0),
               "custo_usd": float(resultado.get("total_cost_usd") or 0.0),
               "duracao_s": round(float(resultado.get("duration_ms") or 0) / 1000, 1),
               "voltas": int(resultado.get("num_turns") or 0)}
    except (TypeError, ValueError, AttributeError):
        return None
    return uso if any(uso.values()) else None


def _texto_do_evento(evento: dict) -> str:
    return " ".join(b.get("text", "") for b in evento.get("message", {}).get("content", []) if b.get("type") == "text")


class ExecutorClaude:
    def __init__(self, executavel: str | None = None):
        self.executavel = executavel
        self._proc: subprocess.Popen | None = None
        self._parado = False

    def parar(self) -> None:
        """Painel fechando: o Claude não pode continuar rodando escondido, nem começar outro depois."""
        self._parado = True
        if self._proc:
            encerrar_arvore(self._proc)

    def rodar(self, pedido: PedidoClaude, ao_evento: Callable[[str], None]) -> ResultadoClaude:
        if self._parado:
            return ResultadoClaude(ok=False, mensagem="O painel está fechando.")
        exe = self.executavel or shutil.which("claude")
        if not exe:
            raise ClaudeNaoInstalado()
        cmd = comando(exe, pedido)
        env = dict(os.environ)
        if pedido.config_dir:
            env["CLAUDE_CONFIG_DIR"] = str(pedido.config_dir)
        proc = self._proc = subprocess.Popen(cmd, cwd=pedido.pasta, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                             stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                                             **GRUPO_PROPRIO)
        try:
            return self._acompanhar(proc, pedido, ao_evento)
        finally:
            encerrar_arvore(proc)  # se algo der errado no meio (até no log), o Claude não fica órfão
            self._proc = None

    def _acompanhar(self, proc: subprocess.Popen, pedido: PedidoClaude, ao_evento) -> ResultadoClaude:
        proc.stdin.write(pedido.texto)  # o pedido vai pela entrada padrão: sem limite de linha de comando
        proc.stdin.close()
        sessao, resultado, aviso_de_limite, skills, modelo = pedido.sessao, None, None, [], None
        for linha in proc.stdout:
            linha = linha.strip()
            if not linha:
                continue
            try:
                evento = json.loads(linha)
            except ValueError:
                if not linha.startswith("[mcp-sdk]"):  # ruído interno do Claude Code, não interessa no log
                    ao_evento(linha[:300])
                continue
            if evento.get("session_id") and evento["session_id"] != sessao and pedido.ao_sessao:
                try:
                    pedido.ao_sessao(evento["session_id"])
                except Exception:  # noqa: BLE001 - anotar a conversa é um extra: o Claude segue trabalhando
                    pass
            sessao = evento.get("session_id") or sessao
            modelo = _modelo(evento) or modelo
            if evento.get("error") == "rate_limit" and aviso_de_limite is None:
                aviso_de_limite = _texto_do_evento(evento) or "limit reached"
            skills += _skills(evento)
            if evento.get("type") == "result":
                resultado = evento
            elif (texto := _resumo(evento)):
                ao_evento(texto)
        proc.wait()
        uso = uso_do_resultado(resultado)
        texto_final = str((resultado or {}).get("result") or "")
        deu_erro = resultado is None or bool(resultado.get("is_error"))
        # um resumo que só cita "rate limit" numa execução que deu certo não bloqueia a conta
        if aviso_de_limite:  # o Claude avisou pelo evento: é limite, mesmo que o texto venha num formato novo
            limite, renova = True, renovacao(aviso_de_limite)
        else:
            limite, renova = ler_limite(texto_final) if deu_erro else (False, None)
        if limite:
            return ResultadoClaude(ok=False, sessao=sessao, mensagem=(aviso_de_limite or texto_final)[:300],
                                   limite=True, renova_em=renova, skills=skills, modelo=modelo, uso=uso)
        if resultado is None:
            return ResultadoClaude(ok=False, sessao=sessao, mensagem=f"O Claude saiu sem terminar (código {proc.returncode}).",
                                   skills=skills, modelo=modelo)
        if resultado.get("is_error"):
            return ResultadoClaude(ok=False, sessao=sessao, mensagem=str(resultado.get("result") or "O Claude terminou com erro.")[:500],
                                   skills=skills, modelo=modelo, uso=uso)
        return ResultadoClaude(ok=True, sessao=sessao, texto=texto_final.strip(), skills=skills, modelo=modelo, uso=uso)
