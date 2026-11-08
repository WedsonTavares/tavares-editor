"""Tarefa 26: a Conversa do vídeo e do canal, no Inspetor."""
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

from servidor import mensagens
from servidor.conversa import Alvo, CanalDoAlvo, ConversaOcupada, PropostaRecusada
from servidor.etapas import EtapaRecusada


class Proposta(BaseModel):
    """Tarefa 32: a regra que o Claude da Conversa propõe. Só entra com Aprovar."""
    id: str
    onde: Literal["canal", "fabrica"]  # a skill do canal ou as regras da Fábrica (todos os canais)
    o_que_muda: str
    regra: str                         # o texto exato que entra
    estado: Literal["pendente", "aprovada", "descartada"]


class Mensagem(BaseModel):
    quem: Literal["voce", "claude", "painel"]
    tipo: Literal["mensagem", "pedido", "perguntas", "respostas"] = "mensagem"
    texto: str
    em: str | None = None
    etapa: str | None = None  # o pedido de correção, as perguntas e as respostas são de uma etapa
    proposta: Proposta | None = None


class EtapaDaConversa(BaseModel):
    id: int
    numero: int
    rotulo: str = ""  # como aparece na tela (6M a 9M no vídeo de material)
    nome: str
    estado: str


class Conversa(BaseModel):
    mensagens: list[Mensagem]
    respondendo: bool                       # o Claude está respondendo esta conversa
    ocupada: bool                           # o Claude da conversa está respondendo (esta ou outra): espere
    etapa_esperando: EtapaDaConversa | None  # esperando a sua aprovação: a primeira escolha do "Pedir correção"
    corrigiveis: list[EtapaDaConversa]       # as etapas que aceitam um pedido de correção agora
    etapa_perguntando: EtapaDaConversa | None  # o Claude perguntou no meio desta etapa: responda pelo formulário


class MensagemNova(BaseModel):
    texto: str
    etapa_id: int | None = None  # com ela, é um pedido de correção nessa etapa; sem ela, uma pergunta

    @field_validator("texto")
    @classmethod
    def texto_ok(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Escreva a mensagem antes de mandar.")
        if len(v) > mensagens.TAMANHO_MAXIMO:
            raise ValueError(f"A mensagem passou de {mensagens.TAMANHO_MAXIMO} letras. Divida em duas.")
        return v


Decisao = Literal["aprovar", "descartar"]  # tarefa 32: o que você fez com a proposta de regra


class Ok(BaseModel):
    ok: bool = True


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["conversa"])

    def alvo_do_video(video_id: int) -> Alvo:
        with ctx.banco.conexao() as con:
            v = con.execute("SELECT v.id, v.titulo, v.pasta, c.id AS canal_id, c.nome AS canal, c.pasta AS canal_pasta, n.perfil_id,"
                            " p.nome AS perfil_nome"
                            " FROM video v JOIN canal c ON c.id = v.canal_id JOIN nicho n ON n.id = c.nicho_id"
                            " JOIN perfil p ON p.id = n.perfil_id WHERE v.id = ?", (video_id,)).fetchone()
        if not v:
            raise HTTPException(404, "Vídeo não encontrado.")
        return Alvo("videos", v["id"], Path(v["pasta"]), v["perfil_id"], v["perfil_nome"],
                    f'o vídeo "{v["titulo"]}" do canal {v["canal"]}',
                    CanalDoAlvo(v["canal_id"], Path(v["canal_pasta"]), v["canal"]), extras=[Path(v["canal_pasta"])])

    def alvo_do_canal(canal_id: int) -> Alvo:
        with ctx.banco.conexao() as con:
            c = con.execute("SELECT c.id, c.nome, c.pasta, n.perfil_id, p.nome AS perfil_nome FROM canal c"
                            " JOIN nicho n ON n.id = c.nicho_id JOIN perfil p ON p.id = n.perfil_id WHERE c.id = ?",
                            (canal_id,)).fetchone()
        if not c:
            raise HTTPException(404, "Canal não encontrado.")
        return Alvo("canais", c["id"], Path(c["pasta"]), c["perfil_id"], c["perfil_nome"], f"o canal {c['nome']}",
                    CanalDoAlvo(c["id"], Path(c["pasta"]), c["nome"]))

    def ver(alvo: Alvo) -> Conversa:
        # primeiro o "respondendo", depois as mensagens: a resposta é gravada antes de ele virar falso
        respondendo, ocupada = ctx.conversas.respondendo(alvo), ctx.conversas.ocupada()
        etapas = ctx.etapas.do_video(alvo.id) if alvo.tipo == "videos" else ctx.etapas.do_canal(alvo.id)
        resumo = lambda e: EtapaDaConversa(id=e["id"], numero=e["numero"], rotulo=e.get("rotulo", ""), nome=e["nome"],  # noqa: E731
                                           estado=e["estado"])
        primeira = lambda estado: next((resumo(e) for e in etapas if e["estado"] == estado), None)  # noqa: E731
        return Conversa(mensagens=[Mensagem(**m) for m in mensagens.ler(alvo.pasta)], respondendo=respondendo,
                        ocupada=ocupada, etapa_esperando=primeira("esperando_aprovacao"),
                        corrigiveis=[resumo(e) for e in etapas if ctx.etapas.corrigivel(e)],
                        etapa_perguntando=primeira("esperando_resposta"))

    def mandar(alvo: Alvo, nova: MensagemNova) -> Ok:
        if not alvo.pasta.is_dir():
            raise HTTPException(409, "A pasta sumiu do disco. Confira se ela foi movida ou apagada.")
        try:
            if nova.etapa_id is None:
                ctx.conversas.perguntar(alvo, nova.texto)
            else:
                daqui = ctx.etapas.do_video(alvo.id) if alvo.tipo == "videos" else ctx.etapas.do_canal(alvo.id)
                if nova.etapa_id not in {e["id"] for e in daqui}:
                    raise HTTPException(404, "Essa etapa não é deste vídeo." if alvo.tipo == "videos" else "Essa etapa não é deste canal.")
                ctx.conversas.pedir_correcao(alvo, nova.etapa_id, nova.texto)
        except ConversaOcupada as e:
            raise HTTPException(409, e.mensagem) from e
        except EtapaRecusada as e:
            raise HTTPException(e.status, e.mensagem) from e
        return Ok()

    def decidir(alvo: Alvo, proposta_id: str, decisao: str) -> Ok:
        try:
            ctx.conversas.decidir(alvo, proposta_id, aprovar=decisao == "aprovar")
        except PropostaRecusada as e:
            raise HTTPException(409, e.mensagem) from e
        return Ok()

    @r.get("/videos/{video_id}/conversa", response_model=Conversa)
    def conversa_do_video(video_id: int):
        return ver(alvo_do_video(video_id))

    @r.post("/videos/{video_id}/conversa", response_model=Ok, status_code=202)
    def mandar_no_video(video_id: int, nova: MensagemNova):
        return mandar(alvo_do_video(video_id), nova)

    @r.get("/canais/{canal_id}/conversa", response_model=Conversa)
    def conversa_do_canal(canal_id: int):
        return ver(alvo_do_canal(canal_id))

    @r.post("/canais/{canal_id}/conversa", response_model=Ok, status_code=202)
    def mandar_no_canal(canal_id: int, nova: MensagemNova):
        return mandar(alvo_do_canal(canal_id), nova)

    @r.post("/videos/{video_id}/conversa/propostas/{proposta_id}/{decisao}", response_model=Ok)
    def decidir_regra_no_video(video_id: int, proposta_id: str, decisao: Decisao):
        return decidir(alvo_do_video(video_id), proposta_id, decisao)

    @r.post("/canais/{canal_id}/conversa/propostas/{proposta_id}/{decisao}", response_model=Ok)
    def decidir_regra_no_canal(canal_id: int, proposta_id: str, decisao: Decisao):
        return decidir(alvo_do_canal(canal_id), proposta_id, decisao)

    return r
