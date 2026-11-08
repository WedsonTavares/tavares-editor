"""Tarefa 26: a Conversa no Inspetor (pedido do Wedson em 08/11).

Cada vídeo e cada canal tem uma conversa, guardada em conversa.json na pasta dele (servidor.mensagens). Por ela:

- Perguntar: o Claude responde lendo os arquivos do vídeo e do canal, sem mudar nada (pode perguntar de volta);
- Pedir correção numa etapa do vídeo: a que espera aprovação é reprovada com o pedido, e a que já foi feita é refeita
  com ele (Etapas.pedir_correcao). Os dois rodam de novo uma vez só, já com o pedido;
- as perguntas que o Claude faz no meio de uma etapa e as suas respostas também aparecem ali (Etapas grava).

A conversa roda ao lado da fila, num processo do Claude só dela, uma resposta de cada vez no painel todo, pelo rodízio
de contas. Fecha junto com o painel.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path

from servidor import mensagens, pautas
from servidor.claude import ClaudeNaoInstalado, PedidoClaude
from servidor.etapas import PEDIDOS, EsperandoConta, FalhaDaEtapa

FERRAMENTAS_DE_LEITURA = ["Read", "Glob", "Grep", "Skill"]
MENSAGENS_NO_PEDIDO = 12  # as últimas da conversa vão junto, para o Claude seguir o assunto


class ConversaOcupada(Exception):
    mensagem = "O Claude está respondendo outra conversa. Espere a resposta e mande de novo."


@dataclass
class Alvo:
    tipo: str          # "videos" ou "canais", como na rota
    id: int
    pasta: Path
    perfil_id: int
    perfil_nome: str
    descricao: str     # quem é: "o vídeo X do canal Y" ou "o canal Y"
    extras: list[Path] = field(default_factory=list)  # o vídeo também lê a pasta do canal


class Conversas:
    def __init__(self, ctx, claude):
        self.ctx, self.claude = ctx, claude
        self._trava = threading.Lock()
        self._respondendo: tuple[str, int] | None = None

    def respondendo(self, alvo: Alvo) -> bool:
        return self._respondendo == (alvo.tipo, alvo.id)

    def ocupada(self) -> bool:
        return self._respondendo is not None

    def _acrescentar(self, alvo: Alvo, quem: str, texto: str, nota: str | None = None) -> None:
        mensagens.acrescentar(alvo.pasta, quem, texto, nota=nota)
        self.ctx.eventos.publicar("conversa", {"alvo": alvo.tipo, "id": alvo.id})

    # ------------------------------------------------------------------------------------- pedir correção
    def pedir_correcao(self, alvo: Alvo, etapa_id: int, texto: str) -> None:
        aviso = self.ctx.etapas.pedir_correcao(etapa_id, texto)  # grava o pedido na conversa; EtapaRecusada sobe
        self._acrescentar(alvo, "painel", aviso)

    # ------------------------------------------------------------------------------------- perguntar
    def perguntar(self, alvo: Alvo, texto: str) -> None:
        with self._trava:
            if self._respondendo is not None:
                raise ConversaOcupada()
            self._respondendo = (alvo.tipo, alvo.id)
        try:
            self._acrescentar(alvo, "voce", texto, nota=f"Na Conversa, {alvo.perfil_nome} perguntou: {texto}")
            self._anotar(alvo)
            pedido = PedidoClaude(pasta=alvo.pasta, texto=self._pedido(alvo, texto), ferramentas=FERRAMENTAS_DE_LEITURA,
                                  pastas_extras=alvo.extras, so_leitura=True)
            threading.Thread(target=self._responder, args=(alvo, pedido), daemon=True,
                             name=f"conversa-{alvo.tipo}-{alvo.id}").start()
        except BaseException:
            self._respondendo = None
            raise

    def _responder(self, alvo: Alvo, pedido: PedidoClaude) -> None:
        try:
            resultado = self.ctx.etapas.rodar_no_rodizio(pedido, alvo.perfil_id, lambda _linha: None, claude=self.claude)
            if resultado.ok and resultado.texto:
                self._acrescentar(alvo, "claude", resultado.texto, nota=f"O Claude respondeu na Conversa: {resultado.texto}")
                self._anotar(alvo)
            else:
                self._acrescentar(alvo, "painel", f"O Claude não respondeu: {resultado.mensagem or 'terminou sem resposta'}. "
                                                  "Mande de novo.")
        except EsperandoConta as e:
            self._acrescentar(alvo, "painel", f"Sem conta do Claude livre agora: {e.mensagem} Todas bateram no limite de uso; "
                                              "mande a mensagem de novo quando liberar.")
        except (FalhaDaEtapa, ClaudeNaoInstalado) as e:
            self._acrescentar(alvo, "painel", getattr(e, "mensagem", None) or str(e))
        except Exception as e:  # noqa: BLE001 - a conversa nunca derruba o painel
            self._acrescentar(alvo, "painel", f"Deu um erro na conversa: {e}")
        finally:
            self._respondendo = None
            self.ctx.eventos.publicar("conversa", {"alvo": alvo.tipo, "id": alvo.id})

    def _anotar(self, alvo: Alvo) -> None:
        """As notas vão para o CONTEXTO.md, para as próximas etapas e outras contas saberem. Com uma etapa do vídeo
        rodando, esperam: ela confere se o Claude atualizou o CONTEXTO.md, e a fila grava as notas quando ela termina."""
        etapas = self.ctx.etapas.do_video(alvo.id) if alvo.tipo == "videos" else self.ctx.etapas.do_canal(alvo.id)
        if any(e["estado"] == "rodando" for e in etapas):
            return
        mensagens.anotar_pendentes(alvo.pasta)

    def _pedido(self, alvo: Alvo, texto: str) -> str:
        anteriores = mensagens.ler(alvo.pasta)[:-1][-MENSAGENS_NO_PEDIDO:]  # a última é a que acabou de chegar
        nomes = {"voce": alvo.perfil_nome, "claude": "Você (Claude)", "painel": "Painel"}
        historico = "\n".join(f"{nomes[m['quem']]}: {m['texto']}" for m in anteriores)
        return (PEDIDOS / "conversa.md").read_text(encoding="utf-8").format(
            quem=alvo.perfil_nome, alvo=alvo.descricao, situacao=self._situacao(alvo),
            historico=historico or "(primeira mensagem)", texto=texto)

    def _situacao(self, alvo: Alvo) -> str:
        if alvo.tipo == "videos":
            return "Etapas do vídeo agora:\n" + "\n".join(
                f"- {e['numero']}. {e['nome']}: {e['estado'].replace('_', ' ')}" for e in self.ctx.etapas.do_video(alvo.id))
        with self.ctx.banco.conexao() as con:
            videos = [dict(v) for v in con.execute("SELECT id, numero, titulo, pasta FROM video WHERE canal_id = ?"
                                                   " ORDER BY numero", (alvo.id,))]
        linhas = []
        for v in videos:
            atual = self.ctx.etapas.atual(v["id"])
            onde = f"{atual['nome']} ({atual['estado'].replace('_', ' ')})" if atual else "todas as etapas feitas"
            linhas.append(f"- {v['numero']:02d}. {v['titulo']}: {onde}")
        pastas = {v["id"]: v["pasta"] for v in videos}
        para_fazer = [f"- pauta {p['numero']:02d}. {p['titulo']}{'' if p['aprovada'] else ' (a aprovar)'}"
                      for p in pautas.ler(alvo.pasta) if pautas.video_da_pauta(p, pastas) is None]
        return ("Vídeos do canal no painel:\n" + ("\n".join(linhas) or "- nenhum ainda")
                + "\n\nPautas que ainda não viraram vídeo (pautas.json; as marcadas \"a aprovar\" esperam a aprovação 2):\n"
                + ("\n".join(para_fazer) or "- nenhuma"))

    def parar(self) -> None:
        if self.claude is not self.ctx.claude:  # nos testes, o Claude falso é o mesmo da fila, que já para sozinho
            self.claude.parar()
