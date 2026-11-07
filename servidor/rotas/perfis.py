"""Perfis: quem está usando o painel, cada um com a sua pasta do estúdio."""
import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

from servidor.estudio import normalizar, preparar_estudio, se_sobrepoem
from servidor.nomes import nome_de_pasta

LIMITE_NOME = 60


def chave_do_nome(nome: str) -> str:
    """Dois nomes iguais a menos de espaços e maiúsculas são o mesmo perfil."""
    return " ".join(nome.split()).casefold()


class Perfil(BaseModel):
    id: int
    nome: str
    pasta_estudio: str


class PerfilNovo(BaseModel):
    nome: str
    pasta_estudio: str

    @field_validator("nome")
    @classmethod
    def nome_preenchido(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Digite um nome para o perfil.")
        if len(v) > LIMITE_NOME:
            raise ValueError(f"Use um nome com até {LIMITE_NOME} letras.")
        return v

    @field_validator("pasta_estudio")
    @classmethod
    def pasta_completa(cls, v: str) -> str:
        if not Path(v).is_absolute():
            raise ValueError("Escolha a pasta pela janela de pastas (o caminho precisa ser completo).")
        return str(normalizar(v))


class PastaSugerida(BaseModel):
    pasta: str


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api/perfis", tags=["perfis"])

    @r.get("", response_model=list[Perfil])
    def listar_perfis():
        with ctx.banco.conexao() as con:
            linhas = con.execute("SELECT id, nome, pasta_estudio FROM perfil ORDER BY chave").fetchall()
        return [Perfil(**dict(linha)) for linha in linhas]

    @r.post("", response_model=Perfil, status_code=201)
    def criar_perfil(novo: PerfilNovo):
        pasta = Path(novo.pasta_estudio)
        with ctx.banco.conexao() as con:
            for outro in con.execute("SELECT nome, pasta_estudio FROM perfil").fetchall():
                if se_sobrepoem(pasta, Path(outro["pasta_estudio"])):
                    raise HTTPException(409, f"Essa pasta já é do perfil {outro['nome']}. Escolha outra.")
            try:
                cur = con.execute("INSERT INTO perfil (nome, chave, pasta_estudio) VALUES (?, ?, ?)",
                                  (novo.nome, chave_do_nome(novo.nome), str(pasta)))
            except sqlite3.IntegrityError as e:
                raise HTTPException(409, f"Já existe um perfil chamado {novo.nome}.") from e
            try:
                preparar_estudio(pasta)  # só depois do INSERT dar certo; se falhar, o INSERT é desfeito
            except OSError as e:
                raise HTTPException(400, f"Não consegui criar a pasta do estúdio: {e.strerror or e}.") from e
            return Perfil(id=cur.lastrowid, nome=novo.nome, pasta_estudio=str(pasta))

    @r.get("/sugestao-de-pasta", response_model=PastaSugerida)
    def sugerir_pasta(nome: str):
        return PastaSugerida(pasta=str(ctx.sistema.area_de_trabalho() / "Tavares Editor" / "estudio" / nome_de_pasta(nome)))

    return r
