"""Contas do Claude: cadastro, login, ordem por perfil e situação (livre ou no limite)."""
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, field_validator

from servidor.contas import situacao_do_login


class ContaNova(BaseModel):
    nome: str

    @field_validator("nome")
    @classmethod
    def nome_ok(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Dê um nome para a conta (ex.: Wedson 81).")
        return v[:40]


class ContaClaude(BaseModel):
    id: int
    nome: str
    pasta: str
    com_login: bool
    email: str | None
    bloqueada_ate: datetime | None


class OrdemDasContas(BaseModel):
    contas: list[int]


class Ok(BaseModel):
    ok: bool = True


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["contas"])

    def publica(c) -> ContaClaude:
        com_login, email = situacao_do_login(c.pasta)
        livre = c.bloqueada_ate is None or c.bloqueada_ate <= datetime.now()
        return ContaClaude(id=c.id, nome=c.nome, pasta=str(c.pasta), com_login=com_login, email=email,
                           bloqueada_ate=None if livre else c.bloqueada_ate)

    def conta_ou_404(conta_id: int):
        conta = next((c for c in ctx.contas.todas() if c.id == conta_id), None)
        if not conta:
            raise HTTPException(404, "Conta não encontrada.")
        return conta

    @r.get("/contas", response_model=list[ContaClaude])
    def listar():
        return [publica(c) for c in ctx.contas.todas()]

    @r.post("/contas", response_model=ContaClaude, status_code=201)
    def cadastrar(nova: ContaNova):
        if any(c.nome.casefold() == nova.nome.casefold() for c in ctx.contas.todas()):
            raise HTTPException(409, f"Já existe uma conta chamada {nova.nome}.")
        return publica(ctx.contas.cadastrar(nova.nome))

    @r.post("/contas/{conta_id}/entrar", response_model=Ok)
    async def entrar(conta_id: int):
        """Abre o terminal com o Claude nesta conta: lá você digita /login e entra com o e-mail dela."""
        conta = conta_ou_404(conta_id)
        neutra = ctx.contas.raiz / "_login"  # nunca a pasta da conta: o .credentials.json ficaria ao alcance das ferramentas
        neutra.mkdir(parents=True, exist_ok=True)
        await run_in_threadpool(ctx.sistema.abrir_terminal, neutra, conta.pasta, ["claude"])
        return Ok()

    @r.post("/contas/{conta_id}/liberar", response_model=Ok)
    def liberar(conta_id: int):
        """Para quando você sabe que o limite já renovou: a conta volta a ser usada na hora."""
        conta_ou_404(conta_id)
        ctx.contas.liberar(conta_id)
        ctx.etapas.retomar_esperando_conta()
        return Ok()

    @r.delete("/contas/{conta_id}", response_model=Ok)
    def remover(conta_id: int):
        """Tarefa 125: tira a conta do rodízio; a pasta do login fica no PC (ver Contas.remover)."""
        conta_ou_404(conta_id)
        ctx.contas.remover(conta_id)
        return Ok()

    @r.get("/perfis/{perfil_id}/ordem-das-contas", response_model=OrdemDasContas)
    def ver_ordem(perfil_id: int):
        return OrdemDasContas(contas=[c.id for c in ctx.contas.ordem(perfil_id)])

    @r.put("/perfis/{perfil_id}/ordem-das-contas", response_model=OrdemDasContas)
    def mudar_ordem(perfil_id: int, ordem: OrdemDasContas):
        conhecidas = {c.id for c in ctx.contas.todas()}
        if set(ordem.contas) - conhecidas:
            raise HTTPException(400, "Há conta desconhecida na ordem.")
        ctx.contas.definir_ordem(perfil_id, ordem.contas)
        return OrdemDasContas(contas=[c.id for c in ctx.contas.ordem(perfil_id)])

    return r
