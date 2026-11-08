"""Tarefa 26: a Conversa no Inspetor (pedido do Wedson em 08/11).

Cada vídeo e cada canal tem uma conversa, guardada em conversa.json na pasta dele (servidor.mensagens). Por ela:

- Perguntar: o Claude responde lendo os arquivos do vídeo e do canal, sem mudar nada (pode perguntar de volta);
- Pedir correção numa etapa do vídeo: a que espera aprovação é reprovada com o pedido, e a que já foi feita é refeita
  com ele (Etapas.pedir_correcao). Os dois rodam de novo uma vez só, já com o pedido;
- as perguntas que o Claude faz no meio de uma etapa e as suas respostas também aparecem ali (Etapas grava);
- propor uma regra (tarefa 32): o Claude escreve a proposta na resposta, numa linha "PROPOSTA DE REGRA: {...}", e o
  painel mostra com Aprovar e Descartar. Ele continua só lendo: quem grava a regra é o painel, depois do sim. A regra do
  canal entra numa versão nova da skill do canal; a da Fábrica, nas regras aprovadas (servidor.regras_da_fabrica).

A conversa roda ao lado da fila, num processo do Claude só dela, uma resposta de cada vez no painel todo, pelo rodízio
de contas. Fecha junto com o painel.
"""
from __future__ import annotations

import json
import re
import threading
import unicodedata
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

from servidor import mensagens, pautas, regras_da_fabrica, skill_do_canal
from servidor.claude import ClaudeNaoInstalado, PedidoClaude
from servidor.etapas import PEDIDOS, EsperandoConta, FalhaDaEtapa

FERRAMENTAS_DE_LEITURA = ["Read", "Glob", "Grep", "Skill"]
MENSAGENS_NO_PEDIDO = 12  # as últimas da conversa vão junto, para o Claude seguir o assunto
# a marca da proposta, mesmo com os tropeços comuns do Claude: negrito, crases, citação, minúsculas
MARCA_DA_PROPOSTA = re.compile(r"^[ \t>*_`]*PROPOSTA DE REGRA[ \t*_`]*:", re.IGNORECASE | re.MULTILINE)
ONDE = ("canal", "fabrica")
TAMANHO_DA_REGRA = 1500


class ConversaOcupada(Exception):
    mensagem = "O Claude está respondendo outra conversa. Espere a resposta e mande de novo."


class PropostaRecusada(Exception):
    def __init__(self, mensagem: str):
        super().__init__(mensagem)
        self.mensagem = mensagem


class RespostaSeparada(NamedTuple):
    texto: str             # o que aparece no balão: a resposta sem a proposta, com o aviso se ela veio errada
    proposta: dict | None  # a proposta de regra (pendente, com um id), se veio certa


def _ler_proposta(texto: str, depois_da_marca: int) -> dict | None:
    """O JSON logo depois da marca (na mesma linha ou na seguinte, até entre crases e em várias linhas), conferido."""
    abre = texto.find("{", depois_da_marca)
    if abre < 0 or abre - depois_da_marca > 40:
        return None
    try:
        dados, _fim = json.JSONDecoder().raw_decode(texto, abre)
    except ValueError:
        return None
    if not isinstance(dados, dict):
        return None
    onde = unicodedata.normalize("NFKD", str(dados.get("onde", ""))).encode("ascii", "ignore").decode().strip().lower()
    o_que_muda, regra = dados.get("o_que_muda"), dados.get("regra")
    if onde not in ONDE or not all(isinstance(v, str) and v.strip() for v in (o_que_muda, regra)) or len(regra) > TAMANHO_DA_REGRA:
        return None
    return {"id": uuid.uuid4().hex[:12], "onde": onde, "o_que_muda": " ".join(o_que_muda.split()),
            "regra": " ".join(regra.split()), "estado": "pendente"}


def separar_proposta(resposta: str) -> RespostaSeparada:
    """Separa da resposta do Claude a proposta de regra, que vem no fim (o pedido manda). Tudo da marca em diante sai do
    balão. Proposta que o painel não entende, ou mais de uma, viram aviso no lugar dela."""
    marcas = list(MARCA_DA_PROPOSTA.finditer(resposta))
    if not marcas:
        return RespostaSeparada(resposta.strip(), None)
    proposta = _ler_proposta(resposta, marcas[0].end())
    avisos = [resposta[:marcas[0].start()].strip()]
    if proposta is None:
        avisos.append("(O painel não entendeu a proposta de regra desta resposta. Peça de novo.)")
    if len(marcas) > 1:
        avisos.append("(Veio mais de uma proposta: o painel mostra só a primeira. Peça as outras de novo, uma proposta por vez.)")
    return RespostaSeparada("\n\n".join(a for a in avisos if a) or "Proponho esta regra:", proposta)


@dataclass
class CanalDoAlvo:
    """O canal do vídeo (ou o próprio canal): onde entra a regra do canal."""
    id: int
    pasta: Path
    nome: str


@dataclass
class Alvo:
    tipo: str          # "videos" ou "canais", como na rota
    id: int
    pasta: Path
    perfil_id: int
    perfil_nome: str
    descricao: str     # quem é: "o vídeo X do canal Y" ou "o canal Y"
    canal: CanalDoAlvo
    extras: list[Path] = field(default_factory=list)  # o vídeo também lê a pasta do canal


class Conversas:
    def __init__(self, ctx, claude):
        self.ctx, self.claude = ctx, claude
        self._trava = threading.Lock()
        self._decidindo = threading.Lock()  # dois cliques em Aprovar não gravam a regra duas vezes
        self._respondendo: tuple[str, int] | None = None

    def respondendo(self, alvo: Alvo) -> bool:
        return self._respondendo == (alvo.tipo, alvo.id)

    def ocupada(self) -> bool:
        return self._respondendo is not None

    def _acrescentar(self, alvo: Alvo, quem: str, texto: str, nota: str | None = None, proposta: dict | None = None) -> None:
        mensagens.acrescentar(alvo.pasta, quem, texto, nota=nota, proposta=proposta)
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
                texto, proposta = separar_proposta(resultado.texto)
                self._acrescentar(alvo, "claude", texto, nota=f"O Claude respondeu na Conversa: {texto}", proposta=proposta)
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

    # ------------------------------------------------------------------------------------- propostas de regra
    def decidir(self, alvo: Alvo, proposta_id: str, aprovar: bool) -> str:
        """Aprovar grava a regra (na skill do canal ou nas regras da Fábrica) e anota no CONTEXTO.md; descartar não muda
        nada. A proposta é decidida uma vez só; e, se a marcação falhar depois de a regra entrar, um segundo Aprovar não
        a põe de novo (as duas gravações ignoram a regra que já está lá). Devolve o aviso que aparece na conversa."""
        with self._decidindo:
            proposta = mensagens.proposta(alvo.pasta, proposta_id)
            if proposta is None:
                raise PropostaRecusada("Essa proposta não existe mais nesta conversa.")
            if proposta["estado"] != "pendente":
                raise PropostaRecusada(f"Essa proposta já foi {proposta['estado']}.")
            aviso = self._gravar_regra(alvo, proposta) if aprovar else "Proposta de regra descartada. Nada mudou."
            mensagens.marcar_proposta(alvo.pasta, proposta_id, "aprovada" if aprovar else "descartada")
        if not aprovar:
            self._acrescentar(alvo, "painel", aviso)
            return aviso
        nota = f"{alvo.perfil_nome} aprovou na Conversa a regra \"{proposta['regra']}\". {aviso}"
        self._acrescentar(alvo, "painel", aviso, nota=nota)
        self._anotar(alvo)
        if proposta["onde"] == "canal" and alvo.tipo == "videos":  # a regra é do canal: fica no CONTEXTO.md dele também
            do_canal = Alvo("canais", alvo.canal.id, alvo.canal.pasta, alvo.perfil_id, alvo.perfil_nome,
                            f"o canal {alvo.canal.nome}", alvo.canal)
            self._acrescentar(do_canal, "painel", f"Na Conversa d{alvo.descricao}: {nota}", nota=nota)
            self._anotar(do_canal)
        return aviso

    def _gravar_regra(self, alvo: Alvo, proposta: dict) -> str:
        origem = f"pedido de {alvo.perfil_nome} na Conversa"
        try:
            if proposta["onde"] == "canal":
                versao = skill_do_canal.acrescentar_regra(alvo.canal.pasta, alvo.canal.nome, proposta["regra"],
                                                          proposta["o_que_muda"], origem)
                return f"Regra aprovada: está na skill do canal {alvo.canal.nome}, versão {versao}. Vale a partir do próximo pedido."
            if self.ctx.cfg.pasta_skills is None:
                raise FileNotFoundError("o painel abriu sem a pasta de skills")
            regras_da_fabrica.acrescentar(self.ctx.cfg.pasta_skills, proposta["regra"], origem)
        except FileNotFoundError as e:
            raise PropostaRecusada("O painel não achou a pasta da skill fabrica-videos-dark (skills/ do painel). "
                                   "Confira a instalação e aprove de novo.") from e
        except OSError as e:
            raise PropostaRecusada(f"Não deu para gravar a regra ({e}). Nada mudou; aprove de novo.") from e
        return "Regra aprovada: está nas regras da Fábrica, que valem para todos os canais, a partir do próximo pedido."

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
        regras = "\n".join(f"- {r}" for r in regras_da_fabrica.ler(self.ctx.cfg.pasta_skills)) or "- nenhuma ainda"
        return (PEDIDOS / "conversa.md").read_text(encoding="utf-8").format(
            quem=alvo.perfil_nome, alvo=alvo.descricao, situacao=self._situacao(alvo),
            historico=historico or "(primeira mensagem)", texto=texto, regras_da_fabrica=regras)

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
