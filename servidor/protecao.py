"""Tarefa 49: o painel se protege do Claude que ele mesmo roda e abre. Pedido do Wedson em 10/11: "corrija esses erros e não
deixe acontecer de novo, inclusive os motivos que levaram a tentar alterar; deixe tudo liso".

O que aconteceu em 10/11, no vídeo 11 do Roma em Mapas: o Claude do quadro-chave tentou gerar o projeto por um script, mas as
etapas não têm terminal, e a etapa falhou. O Wedson abriu o Claude Code pela pasta do vídeo para perguntar por quê. Esse
terminal, com poder total, editou um arquivo do próprio painel e tentou mudar as permissões da conta. Por causa da mudança
no painel, o Atualizar travou.

As proteções daqui:
- as instruções da conta: o CLAUDE.md na pasta de cada conta do Claude, que o Claude Code lê em toda sessão daquela conta
  (nas etapas e no terminal). Dizem que o painel, as contas e os dados não se mexem dali, que nas etapas não há terminal e
  que o texto publicado passa pelo humanizer;
- o terminal que o painel abre nasce com --settings: não escreve fora da pasta em que abriu e não edita o painel nem os
  dados (regras de permissão do Claude Code, que valem também para os comandos de arquivo do terminal).
"""
import json
import re
from pathlib import Path

PAINEL = Path(__file__).resolve().parents[1]
INSTRUCOES = "CLAUDE.md"
TERMINAL = "terminal-do-painel.json"
MARCA = "<!-- Escrito pelo painel Tavares Editor (tarefa 49). O painel reescreve este arquivo ao abrir: não edite à mão. -->"


def regra_de_edicao(pasta) -> str:
    """A regra Edit(...) do Claude Code que pega a pasta e tudo dentro dela. Ela vale para Write, Edit e os comandos de
    arquivo do terminal. No Windows, o Claude Code compara caminhos na forma POSIX: C:\\Users\\x vira /c/Users/x, e o
    caminho absoluto leva // na frente."""
    caminho = str(pasta).replace("\\", "/").rstrip("/")
    if re.match(r"^[A-Za-z]:/", caminho):
        caminho = "/" + caminho[0].lower() + caminho[2:]
    return f"Edit(/{caminho}/**)"


def instrucoes(painel: Path, dados: Path) -> str:
    return f"""{MARCA}
# Regras do painel Tavares Editor para esta conta

Esta conta do Claude é usada pelo painel Tavares Editor: nas etapas automáticas dos vídeos e no terminal que o painel abre na pasta de um vídeo ou de um canal.

- O painel não se mexe daqui. Não altere o código dele ({painel}), os dados ({dados}: o banco, as contas, as chaves e os settings.json) nem as permissões do Claude Code. Se resolver um problema pedir uma mudança no painel, explique o que mudar, em qual arquivo e por quê, e diga ao Wedson para pedir no Claude Code do projeto de desenvolvimento do painel. A mudança chega ao painel pelo botão Atualizar.
- Nas etapas automáticas não há terminal (nem Bash, nem PowerShell) e ninguém aprova pedidos. Crie e reescreva arquivos com Write, mude trechos com Edit (inclusive para acrescentar ao CONTEXTO.md) e nunca gere arquivo por script.
- Todo texto que vai ser publicado ou narrado (o roteiro, a fala, o título, a descrição, as tags, o comentário fixado e o texto da capa) passa pela skill humanizer: carregue a skill com a ferramenta Skill antes de entregar.
"""


def gravar_instrucoes(pasta_da_conta: Path, dados: Path, painel: Path = PAINEL) -> None:
    """Escreve o CLAUDE.md da conta (só quando muda). Um CLAUDE.md que não veio do painel é guardado ao lado, não apagado."""
    arq = pasta_da_conta / INSTRUCOES
    texto = instrucoes(painel, dados)
    try:
        if arq.exists():
            atual = arq.read_text(encoding="utf-8", errors="replace")
            if atual == texto:
                return
            if not atual.startswith(MARCA):
                arq.replace(arq.with_name("CLAUDE.antes-do-painel.md"))
        arq.write_text(texto, encoding="utf-8")
    except OSError:
        pass  # a conta segue funcionando; as regras voltam na próxima abertura


def settings_do_terminal(painel: Path, dados: Path) -> dict:
    return {"permissions": {"deny": [regra_de_edicao(painel), regra_de_edicao(dados)],
                            "blockWritesOutsideWorkingDirectories": True}}


def gravar_settings_do_terminal(dados: Path, painel: Path = PAINEL) -> Path:
    """O arquivo que vai no --settings do terminal aberto pelo painel."""
    dados.mkdir(parents=True, exist_ok=True)
    arq = dados / TERMINAL
    arq.write_text(json.dumps(settings_do_terminal(painel, dados), ensure_ascii=False, indent=2), encoding="utf-8")
    return arq
