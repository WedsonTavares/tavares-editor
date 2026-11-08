"""As mensagens da Conversa (tarefa 26), no conversa.json da pasta do vídeo ou do canal.

Quem escreve: você (perguntas, pedidos de correção e respostas), o Claude (respostas e as perguntas que ele faz no meio de
uma etapa) e o painel (avisos). A fila e a conversa gravam ao mesmo tempo, então ler e gravar passam pela mesma trava.

Gravar a conversa nunca derruba quem chamou (reprovar, responder, a fila): se o disco falhar, a mensagem se perde, mas a
etapa segue. Um conversa.json que não dá para ler vai para o lado (conversa-quebrada-*.json) antes da próxima gravação.

Uma mensagem pode levar uma `nota` para o CONTEXTO.md. Com uma etapa do vídeo rodando, a nota espera (a etapa confere se
o Claude atualizou o CONTEXTO.md, e uma nota da conversa enganaria essa conferência); `anotar_pendentes` grava depois.
"""
import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path

from servidor import contexto

ARQUIVO = "conversa.json"
TAMANHO_MAXIMO = 4000
QUEM = ("voce", "claude", "painel")
TIPOS = ("mensagem", "pedido", "perguntas", "respostas")

_TRAVA = threading.Lock()


class _Quebrado(Exception):
    pass


def _ler_arquivo(arq: Path) -> list[dict]:
    """As mensagens válidas; _Quebrado se o arquivo existe e não dá para ler."""
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as e:
        raise _Quebrado() from e
    if not isinstance(dados, dict) or not isinstance(dados.get("mensagens"), list):
        raise _Quebrado()
    validas = [m for m in dados["mensagens"] if isinstance(m, dict) and isinstance(m.get("texto"), str) and m["texto"]
               and m.get("quem") in QUEM and m.get("tipo", "mensagem") in TIPOS]
    # uma proposta de regra estragada (o arquivo mexido à mão) sai da mensagem; a mensagem fica
    return [m if _proposta_valida(m.get("proposta", {})) else {k: v for k, v in m.items() if k != "proposta"} for m in validas]


def _proposta_valida(p) -> bool:
    """Sem proposta (o {} do padrão) também vale."""
    if p == {}:
        return True
    return (isinstance(p, dict) and all(isinstance(p.get(k), str) and p[k] for k in ("id", "onde", "o_que_muda", "regra", "estado"))
            and p["onde"] in ("canal", "fabrica") and p["estado"] in ("pendente", "aprovada", "descartada"))


def ler(pasta: Path) -> list[dict]:
    with _TRAVA:
        try:
            return _ler_arquivo(pasta / ARQUIVO)
        except _Quebrado:
            return []


def _gravar(arq: Path, mensagens: list[dict]) -> None:
    temp = arq.with_suffix(".tmp")
    temp.write_text(json.dumps({"mensagens": mensagens}, ensure_ascii=False, indent=2), encoding="utf-8")
    for tentativa in range(5):
        try:
            os.replace(temp, arq)  # quem lê no meio nunca pega o arquivo pela metade
            return
        except PermissionError:  # no Windows, com o arquivo aberto por outro programa: tenta de novo
            if tentativa == 4:
                raise
            time.sleep(0.1)


def _mensagens_para_gravar(arq: Path) -> list[dict]:
    try:
        return _ler_arquivo(arq)
    except _Quebrado:
        os.replace(arq, arq.with_name(f"conversa-quebrada-{datetime.now():%Y%m%d-%H%M%S-%f}.json"))
        return []


def acrescentar(pasta: Path, quem: str, texto: str, tipo: str = "mensagem", etapa: str | None = None,
                nota: str | None = None, proposta: dict | None = None) -> bool:
    """Acrescenta a mensagem. Devolve False se não deu para gravar (a pasta sumiu, o disco falhou).
    `proposta`: a proposta de regra que o Claude da Conversa fez nessa resposta (tarefa 32)."""
    nova = {"quem": quem, "tipo": tipo, "texto": texto[:TAMANHO_MAXIMO], "em": datetime.now().isoformat(timespec="seconds")}
    if etapa:
        nova["etapa"] = etapa
    if nota:
        nova["nota"] = nota
    if proposta:
        nova["proposta"] = proposta
    with _TRAVA:
        try:
            if not pasta.is_dir():
                return False  # a pasta sumiu: a conversa não recria
            arq = pasta / ARQUIVO
            _gravar(arq, _mensagens_para_gravar(arq) + [nova])
            return True
        except OSError:
            return False


def anotar_pendentes(pasta: Path) -> None:
    """Grava no CONTEXTO.md as notas que esperavam (uma etapa rodava) e tira a marca de pendente."""
    with _TRAVA:
        try:
            arq = pasta / ARQUIVO
            mensagens = _ler_arquivo(arq)
            pendentes = [m for m in mensagens if m.get("nota")]
            if not pendentes or not (pasta / contexto.ARQUIVO).exists():
                return
            for m in pendentes:
                contexto.anexar(pasta, m.pop("nota"))
            _gravar(arq, mensagens)
        except (_Quebrado, OSError):
            return


def proposta(pasta: Path, proposta_id: str) -> dict | None:
    """A proposta de regra com esse id (tarefa 32), ou None."""
    return next((dict(m["proposta"]) for m in ler(pasta) if isinstance(m.get("proposta"), dict)
                 and m["proposta"].get("id") == proposta_id), None)


def marcar_proposta(pasta: Path, proposta_id: str, estado: str) -> bool:
    """Grava a decisão (aprovada ou descartada) na mensagem da proposta. Como o resto da conversa, nunca derruba quem
    chamou: devolve False se não achou a proposta ou não deu para gravar."""
    with _TRAVA:
        try:
            arq = pasta / ARQUIVO
            mensagens = _ler_arquivo(arq)
            achou = [m for m in mensagens if isinstance(m.get("proposta"), dict) and m["proposta"].get("id") == proposta_id]
            for m in achou:
                m["proposta"]["estado"] = estado
            if achou:
                _gravar(arq, mensagens)
            return bool(achou)
        except (_Quebrado, OSError):
            return False
