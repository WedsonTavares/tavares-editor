"""Tela Programas: o que está instalado, a versão de cada um e o Instalar (a tela confirma antes)."""
import threading
import time
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from servidor.programas import SEM_WINGET, JaInstalando, SemComoInstalar


class SituacaoDoPrograma(BaseModel):
    id: str
    nome: str
    para_que: str
    versao: str | None
    situacao: Literal["instalado", "falta", "instalando"]
    so_avisa: bool
    pode_instalar: bool
    mensagem: str | None  # o aviso (VoiceStudio) ou o motivo da última instalação que falhou


class ListaDeProgramas(BaseModel):
    winget: bool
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

    def publica(s, winget: bool) -> SituacaoDoPrograma:
        p, inst = s.programa, programas.instalacao
        instalando = inst.rodando and inst.programa_id == p.id
        situacao = "instalando" if instalando else ("instalado" if s.encontrado else "falta")
        mensagem = p.aviso if (p.so_avisa and not s.encontrado) else inst.resultado.get(p.id)
        return SituacaoDoPrograma(id=p.id, nome=p.nome, para_que=p.para_que, versao=s.versao, situacao=situacao,
                                  so_avisa=p.so_avisa, mensagem=mensagem,
                                  pode_instalar=situacao == "falta" and not p.so_avisa and (winget or p.oficial is not None))

    @r.get("/programas", response_model=ListaDeProgramas)
    async def listar():
        situacoes = await run_in_threadpool(programas.conferir_todos)
        winget = programas.tem_winget()
        return ListaDeProgramas(winget=winget, programas=[publica(s, winget) for s in situacoes])

    @r.get("/programas/instalacao", response_model=AndamentoDaInstalacao)
    def andamento():
        inst = programas.instalacao
        return AndamentoDaInstalacao(programa_id=inst.programa_id, rodando=inst.rodando, log=list(inst.log[-60:]))

    @r.post("/programas/{programa_id}/instalar", response_model=Ok, status_code=202)
    async def instalar(programa_id: str):
        p = next((x for x in programas.catalogo if x.id == programa_id), None)
        if p is None:
            raise HTTPException(404, "Programa desconhecido.")
        if p.so_avisa:
            raise HTTPException(400, p.aviso)
        inst = programas.instalacao
        if inst.rodando:
            em_andamento = next(x.nome for x in programas.catalogo if x.id == inst.programa_id)
            raise HTTPException(409, f"Espere terminar a instalação do {em_andamento}.")
        situacao = await run_in_threadpool(programas.conferir, programa_id)
        if situacao.encontrado:
            raise HTTPException(400, f"O {p.nome} já está instalado.")
        if not programas.tem_winget() and p.oficial is None:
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
            except SemComoInstalar:
                fim = "falta"
            except Exception as e:  # noqa: BLE001 (a tela precisa saber que acabou, com o motivo)
                programas.instalacao.resultado[programa_id] = f"Não deu certo: {e}"
                fim = "falta"
            ctx.eventos.publicar("programa", {"id": programa_id, "situacao": fim})

        threading.Thread(target=rodar, daemon=True, name=f"instalar-{programa_id}").start()
        ctx.eventos.publicar("programa", {"id": programa_id, "situacao": "instalando"})
        return Ok()

    return r

