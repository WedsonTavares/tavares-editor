"""Estúdio: nichos (pasta com o nome) e canais (pastas numeradas), estilos e vozes."""
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, field_validator

from servidor import contexto
from servidor.estilos import ESTILOS, POR_ID, Estilo
import sqlite3

from servidor.estudio import (CaminhoLongo, FalhaNoDisco, PastaJaExiste, criar_com_manifesto, dentro_de, normalizar,
                              pasta_livre, pasta_numerada_livre, se_sobrepoem, uma_criacao_por_vez)
from servidor.voicestudio import VoiceStudioFechado, VozNaoEncontrada

Formato = Literal["vertical", "longo"]
NOME_DO_FORMATO = {"vertical": "Vertical", "longo": "Longo"}


def criar_pasta_de_musica(canal: Path) -> None:
    (canal / "musica").mkdir(exist_ok=True)
    (canal / "musica" / "LEIA.txt").write_text(
        "Ponha aqui a música de fundo do canal (MP3, WAV, M4A ou OGG), por exemplo da Biblioteca de Áudio do YouTube,\n"
        "que não gera reclamação de direitos. A montagem usa a primeira em ordem alfabética.\n", encoding="utf-8")


def erro_de_pasta(e: Exception) -> HTTPException:
    """Problemas ao criar pasta, em português."""
    if isinstance(e, PastaJaExiste):
        return HTTPException(409, f"Já existe uma pasta chamada {e.pasta.name} ali.")
    if isinstance(e, CaminhoLongo):
        return HTTPException(400, "O caminho da pasta ficou longo demais para o Windows. Use um nome mais curto.")
    if isinstance(e, sqlite3.IntegrityError):
        return HTTPException(409, "Essa pasta acabou de ser criada por outro pedido. Confira o Estúdio.")
    return HTTPException(400, f"Não consegui criar a pasta: {e}.")


ERROS_DE_PASTA = (PastaJaExiste, CaminhoLongo, FalhaNoDisco, sqlite3.IntegrityError)


def _preenchido(v: str, oque: str, limite: int) -> str:
    v = " ".join(v.split())
    if not v:
        raise ValueError(f"Digite {oque}.")
    if len(v) > limite:
        raise ValueError(f"Use até {limite} letras em {oque}.")
    return v


class Voz(BaseModel):
    id: str
    nome: str
    idioma: str | None = None


class NichoNovo(BaseModel):
    nome: str
    descricao: str = ""            # vai no nicho.json e no CONTEXTO.md, não no nome da pasta
    pasta_base: str | None = None  # outra pasta, escolhida pela janela (outro disco, por exemplo)

    @field_validator("nome")
    @classmethod
    def nome_ok(cls, v: str) -> str:
        return _preenchido(v, "o nome do nicho", 80)


class CanalNovo(BaseModel):
    nome: str
    canal_modelo: str
    formato: Formato
    estilo: str
    voz: Voz

    @field_validator("nome")
    @classmethod
    def nome_ok(cls, v: str) -> str:
        return _preenchido(v, "o nome do canal", 80)

    @field_validator("canal_modelo")
    @classmethod
    def modelo_ok(cls, v: str) -> str:
        return _preenchido(v, "o canal modelo (link ou @nome)", 300)


class Canal(BaseModel):
    id: int
    numero: int
    nome: str
    pasta: str
    canal_modelo: str
    formato: Formato
    estilo: str
    voz: Voz


class Nicho(BaseModel):
    id: int
    nome: str
    pasta: str
    canais: list[Canal] = []


class Estudio(BaseModel):
    nichos: list[Nicho]


def _canal(linha) -> Canal:
    d = dict(linha)
    return Canal(id=d["id"], numero=d["numero"], nome=d["nome"], pasta=d["pasta"], canal_modelo=d["canal_modelo"],
                 formato=d["formato"], estilo=d["estilo"], voz=Voz(id=d["voz_id"], nome=d["voz_nome"], idioma=d["voz_idioma"]))


def novo_nicho(con, perfil_id: int, base: Path, nome: str, descricao: str = "") -> Nicho:
    """Pasta com o nome do nicho, manifesto e CONTEXTO.md. Erros de pasta saem como ERROS_DE_PASTA."""
    with uma_criacao_por_vez():
        pasta = pasta_livre(base, nome)
        cur = con.execute("INSERT INTO nicho (perfil_id, nome, pasta) VALUES (?, ?, ?)", (perfil_id, nome, str(pasta)))
        criar_com_manifesto(pasta, "nicho.json", {"id": cur.lastrowid, "tipo": "nicho", "nome": nome, "descricao": descricao},
                            depois=lambda p: contexto.criar(p, "nicho", nome + (f". {descricao}" if descricao else "")))
    return Nicho(id=cur.lastrowid, nome=nome, pasta=str(pasta))


def conferir_estilo(novo: "CanalNovo") -> None:
    estilo = POR_ID.get(novo.estilo)
    if estilo is None:
        raise HTTPException(400, "Estilo desconhecido.")
    if not estilo.disponivel:
        raise HTTPException(400, f"O estilo {estilo.nome} ainda não está disponível. {estilo.motivo}")
    if novo.formato not in estilo.formatos:
        aceitos = " ou ".join(NOME_DO_FORMATO[f] for f in estilo.formatos)
        raise HTTPException(400, f"O estilo {estilo.nome} só funciona no formato {aceitos}.")


def novo_canal(con, nicho, novo: "CanalNovo") -> Canal:
    """Pasta numerada dentro do nicho, manifesto, CONTEXTO.md e a pasta de música."""
    with uma_criacao_por_vez():
        numero, pasta = pasta_numerada_livre(Path(nicho["pasta"]), novo.nome)
        cur = con.execute(
            "INSERT INTO canal (nicho_id, numero, nome, pasta, canal_modelo, formato, estilo, voz_id, voz_nome, voz_idioma)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (nicho["id"], numero, novo.nome, str(pasta), novo.canal_modelo, novo.formato, novo.estilo,
             novo.voz.id, novo.voz.nome, novo.voz.idioma))
        criar_com_manifesto(pasta, "canal.json", {
            "id": cur.lastrowid, "tipo": "canal", "numero": numero, "nome": novo.nome,
            "canal_modelo": novo.canal_modelo, "formato": novo.formato, "estilo": novo.estilo,
            "voz": novo.voz.model_dump(exclude_none=True)},
            depois=lambda p: (contexto.criar(p, "canal", f"{numero:02d} - {novo.nome}"), criar_pasta_de_musica(p)))
    return Canal(id=cur.lastrowid, numero=numero, nome=novo.nome, pasta=str(pasta), canal_modelo=novo.canal_modelo,
                 formato=novo.formato, estilo=novo.estilo, voz=novo.voz)


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["estudio"])

    def perfil_ou_404(con, perfil_id: int):
        perfil = con.execute("SELECT * FROM perfil WHERE id = ?", (perfil_id,)).fetchone()
        if not perfil:
            raise HTTPException(404, "Perfil não encontrado.")
        return perfil

    @r.get("/perfis/{perfil_id}/estudio", response_model=Estudio)
    def ver_estudio(perfil_id: int):
        with ctx.banco.conexao() as con:
            perfil_ou_404(con, perfil_id)
            nichos = con.execute("SELECT id, nome, pasta FROM nicho WHERE perfil_id = ? ORDER BY nome COLLATE NOCASE",
                                 (perfil_id,)).fetchall()
            resultado = []
            for n in nichos:
                canais = con.execute("SELECT * FROM canal WHERE nicho_id = ? ORDER BY numero", (n["id"],)).fetchall()
                resultado.append(Nicho(**dict(n), canais=[_canal(c) for c in canais]))
        return Estudio(nichos=resultado)

    @r.post("/perfis/{perfil_id}/nichos", response_model=Nicho, status_code=201)
    def criar_nicho(perfil_id: int, novo: NichoNovo):
        with ctx.banco.conexao() as con:
            estudio = Path(perfil_ou_404(con, perfil_id)["pasta_estudio"])
            base = normalizar(novo.pasta_base) if novo.pasta_base else estudio
            if not (dentro_de(base, [estudio]) or base in ctx.pastas_escolhidas):
                raise HTTPException(403, "Escolha a pasta pela janela de pastas.")
            outros = con.execute("SELECT pasta_estudio FROM perfil WHERE id != ?", (perfil_id,)).fetchall()
            if any(se_sobrepoem(base, Path(o["pasta_estudio"])) for o in outros):
                raise HTTPException(403, "Essa pasta é do estúdio de outro perfil. Escolha outra.")
            try:
                return novo_nicho(con, perfil_id, base, novo.nome, novo.descricao)
            except ERROS_DE_PASTA as e:
                raise erro_de_pasta(e) from e

    @r.post("/nichos/{nicho_id}/canais", response_model=Canal, status_code=201)
    def criar_canal(nicho_id: int, novo: CanalNovo):
        conferir_estilo(novo)
        with ctx.banco.conexao() as con:
            nicho = con.execute("SELECT * FROM nicho WHERE id = ?", (nicho_id,)).fetchone()
            if not nicho:
                raise HTTPException(404, "Nicho não encontrado.")
            try:
                return novo_canal(con, nicho, novo)
            except ERROS_DE_PASTA as e:
                raise erro_de_pasta(e) from e

    @r.get("/estilos", response_model=list[Estilo])
    def listar_estilos():
        return ESTILOS

    @r.get("/vozes", response_model=list[Voz])
    async def listar_vozes():
        try:
            return await run_in_threadpool(ctx.voicestudio.vozes)
        except VoiceStudioFechado as e:
            raise HTTPException(503, VoiceStudioFechado.mensagem) from e

    @r.get("/vozes/{voz_id}/amostra", response_class=Response)
    async def tocar_amostra(voz_id: str):
        try:
            dados, tipo = await run_in_threadpool(ctx.voicestudio.amostra, voz_id)
        except VoiceStudioFechado as e:
            raise HTTPException(503, VoiceStudioFechado.mensagem) from e
        except VozNaoEncontrada as e:
            raise HTTPException(404, "Essa voz não tem amostra no VoiceStudio.") from e
        return Response(content=dados, media_type=tipo)

    return r
