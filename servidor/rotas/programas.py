"""Tela Programas: o que está instalado, a versão de cada um e o Instalar (a tela confirma antes)."""
import threading
import time
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from servidor.programas import LINK_DO_WINGET, SEM_WINGET, JaInstalando


class SituacaoDoPrograma(BaseModel):
    id: str
    nome: str
    para_que: str
    versao: str | None
    situacao: Literal["instalado", "falta", "instalando"]
    so_avisa: bool
    pode_instalar: bool
    como_instala: str     # a confirmação mostra exatamente o que vai rodar
    mensagem: str | None  # o aviso (VoiceStudio, Git sem Git Bash) ou o motivo da última instalação que falhou


class ListaDeProgramas(BaseModel):
    winget: bool
    link_do_winget: str  # onde conseguir o winget (Instalador de Aplicativo da Microsoft)
    programas: list[SituacaoDoPrograma]


class AndamentoDaInstalacao(BaseModel):
    programa_id: str | None
    rodando: bool
    log: list[str]


class Ok(BaseModel):
    ok: bool = True


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["programas"])
    programas = ctx.programas

    def publica(s) -> SituacaoDoPrograma:
        p, inst = s.programa, programas.instalacao
        instalando = inst.rodando and inst.programa_id == p.id
        situacao = "instalando" if instalando else ("instalado" if s.encontrado else "falta")
        mensagem = (p.aviso if p.so_avisa and not s.encontrado else None) or programas.motivo_da_falha(p.id) or s.aviso
        return SituacaoDoPrograma(id=p.id, nome=p.nome, para_que=p.para_que, versao=s.versao, situacao=situacao,
                                  so_avisa=p.so_avisa, mensagem=mensagem, como_instala=programas.como_instala(p),
                                  pode_instalar=situacao == "falta" and programas.pode_instalar(p))

    @r.get("/programas", response_model=ListaDeProgramas)
    async def listar():
        situacoes = await run_in_threadpool(programas.conferir_todos)
        return ListaDeProgramas(winget=programas.tem_winget(), link_do_winget=LINK_DO_WINGET,
                                programas=[publica(s) for s in situacoes])

    @r.get("/programas/instalacao", response_model=AndamentoDaInstalacao)
    def andamento():
        inst = programas.instalacao
        return AndamentoDaInstalacao(programa_id=inst.programa_id, rodando=inst.rodando, log=list(inst.log[-60:]))

    @r.post("/programas/{programa_id}/instalar", response_model=Ok, status_code=202)
    async def instalar(programa_id: str):
        p = programas.programa(programa_id)
        if p is None:
            raise HTTPException(404, "Programa desconhecido.")
        if p.so_avisa:
            raise HTTPException(400, p.aviso)
        inst = programas.instalacao
        if inst.rodando:
            raise HTTPException(409, f"Espere terminar a instalação do {programas.programa(inst.programa_id).nome}.")
        situacao = await run_in_threadpool(programas.conferir, programa_id)
        if situacao.encontrado:
            raise HTTPException(400, f"O {p.nome} já está instalado.")
        if not programas.pode_instalar(p):
            raise HTTPException(409, SEM_WINGET)

        try:
            programas.reservar(programa_id)  # antes de responder: um segundo clique já recebe o 409
        except JaInstalando as e:
            raise HTTPException(409, f"Espere terminar a instalação do {e}.") from e
        ultimo = [0.0]

        def ao_linha(_linha: str) -> None:
            agora = time.monotonic()
            if agora - ultimo[0] > 0.5:  # a barra de progresso do winget manda dezenas de linhas por segundo
                ultimo[0] = agora
                ctx.eventos.publicar("programa", {"id": programa_id, "situacao": "instalando"})

        def rodar() -> None:
            try:
                fim = "instalado" if programas.instalar_reservado(programa_id, ao_linha).encontrado else "falta"
            except Exception:  # noqa: BLE001 (o motivo fica em programas; a tela só precisa saber que acabou)
                fim = "falta"
            ctx.eventos.publicar("programa", {"id": programa_id, "situacao": fim})

        threading.Thread(target=rodar, daemon=True, name=f"instalar-{programa_id}").start()
        ctx.eventos.publicar("programa", {"id": programa_id, "situacao": "instalando"})
        return Ok()

    return r

