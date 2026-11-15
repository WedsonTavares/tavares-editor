"""Estúdio: nichos (pasta com o nome) e canais (pastas numeradas), estilos e vozes."""
import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, field_validator

from servidor.estilos import ESTILOS, POR_ID, Estilo
import sqlite3

from servidor.estudio import (CaminhoLongo, FalhaNoDisco, JaENicho, PastaJaExiste, adotar_nicho, dentro_de, normalizar,
                              novo_canal, novo_nicho, se_sobrepoem)
from servidor.voicestudio import VoiceStudioFechado, VozNaoEncontrada

Formato = Literal["vertical", "longo"]
TipoDeImagem = Literal["pintura", "gravura", "foto"]
NOME_DO_FORMATO = {"vertical": "Vertical", "longo": "Longo"}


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


class NichoExistente(BaseModel):
    pasta: str                     # escolhida pela janela de pastas
    nome: str | None = None        # sem nome, vale o da pasta
    descricao: str = ""


class CanalNovo(BaseModel):
    nome: str
    canal_modelo: str
    formato: Formato
    estilo: str
    voz: Voz
    estudar: bool = False  # tarefa 13: o micropúblico e o formato do canal modelo (etapas 3 e 4) já entram na fila
    tipo_imagem: TipoDeImagem | None = None  # tarefa 14: no documentário, o tipo único das imagens

    @field_validator("nome")
    @classmethod
    def nome_ok(cls, v: str) -> str:
        return _preenchido(v, "o nome do canal", 80)

    @field_validator("canal_modelo")
    @classmethod
    def modelo_ok(cls, v: str) -> str:
        return _preenchido(v, "o canal modelo (link ou @nome)", 300)


class TipoDoCanal(BaseModel):
    tipo_imagem: TipoDeImagem


class TemaDoMapa(BaseModel):  # tarefa 53
    tema: Literal["pergaminho", "satelite", "atlas", "atlas2"]  # tarefa 59: o Atlas; tarefa 87: o Atlas 2.0, num globo só


class DuracaoDoShort(BaseModel):  # tarefa 58 (tarefa 115: até 100 s, no molde do Isso Virou História)
    segundos: Literal[60, 90, 100]


class ModoHistoria(BaseModel):  # tarefa 115
    ligado: bool


class Canal(BaseModel):
    id: int
    numero: int
    nome: str
    pasta: str
    canal_modelo: str
    formato: Formato
    estilo: str
    voz: Voz
    tipo_imagem: TipoDeImagem | None = None  # só no documentário: o tipo único das imagens
    tema_mapa: str | None = None  # tarefa 53: no mapa, o visual (pergaminho ou satélite; vazio é pergaminho)
    duracao_short: int | None = None  # tarefa 58: no vertical, 60 ou 90 segundos (vazio é 60)
    historia: bool = False  # tarefa 115: o modo história do Atlas 2.0


class Nicho(BaseModel):
    id: int
    nome: str
    pasta: str
    adotada: bool = False  # a pasta já era sua antes do painel: apagar nunca a manda para a Lixeira
    canais: list[Canal] = []


class Estudio(BaseModel):
    nichos: list[Nicho]


def _canal(linha) -> Canal:
    d = dict(linha)
    return Canal(id=d["id"], numero=d["numero"], nome=d["nome"], pasta=d["pasta"], canal_modelo=d["canal_modelo"],
                 formato=d["formato"], estilo=d["estilo"], voz=Voz(id=d["voz_id"], nome=d["voz_nome"], idioma=d["voz_idioma"]),
                 tipo_imagem=d.get("tipo_imagem"), tema_mapa=d.get("tema_mapa"), duracao_short=d.get("duracao_short"),
                 historia=bool(d.get("historia")))


def conferir_estilo(novo: "CanalNovo") -> None:
    estilo = POR_ID.get(novo.estilo)
    if estilo is None:
        raise HTTPException(400, "Estilo desconhecido.")
    if not estilo.disponivel:
        raise HTTPException(400, f"O estilo {estilo.nome} ainda não está disponível. {estilo.motivo}")
    if novo.formato not in estilo.formatos:
        aceitos = " ou ".join(NOME_DO_FORMATO[f] for f in estilo.formatos)
        raise HTTPException(400, f"O estilo {estilo.nome} só funciona no formato {aceitos}.")
    if novo.estilo == "documentario" and not novo.tipo_imagem:  # tarefa 14: a trava do tipo único precisa saber qual
        raise HTTPException(400, "Escolha o tipo de imagem do canal (pintura, gravura ou foto): o documentário usa um tipo só, "
                                 "e misturar foi o que reprovou o Vídeo 01.")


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
            nichos = con.execute("SELECT id, nome, pasta, adotada FROM nicho WHERE perfil_id = ? ORDER BY nome COLLATE NOCASE",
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
                nicho_id, pasta = novo_nicho(con, perfil_id, base, novo.nome, novo.descricao)
            except ERROS_DE_PASTA as e:
                raise erro_de_pasta(e) from e
            return Nicho(id=nicho_id, nome=novo.nome, pasta=str(pasta))

    @r.post("/perfis/{perfil_id}/nichos/existente", response_model=Nicho, status_code=201)
    def usar_pasta_existente(perfil_id: int, pedido: NichoExistente):
        """Uma pasta sua que já existe vira nicho, sem mudar nada do que está dentro."""
        pasta = normalizar(pedido.pasta)
        if pasta not in ctx.pastas_escolhidas:
            raise HTTPException(403, "Escolha a pasta pela janela de pastas.")
        try:
            nome = _preenchido(pedido.nome or pasta.name, "o nome do nicho", 80)
        except ValueError as e:
            raise HTTPException(422, f"{e} Escreva um nome mais curto para o nicho.") from e
        with ctx.banco.conexao() as con:
            perfil = perfil_ou_404(con, perfil_id)
            if pasta == normalizar(perfil["pasta_estudio"]):
                raise HTTPException(409, "A pasta do estúdio inteira não vira nicho. Escolha uma pasta dentro dela.")
            outros = con.execute("SELECT pasta_estudio FROM perfil WHERE id != ?", (perfil_id,)).fetchall()
            if any(se_sobrepoem(pasta, Path(o["pasta_estudio"])) for o in outros):
                raise HTTPException(403, "Essa pasta é do estúdio de outro perfil. Escolha outra.")
            no_painel = [(l["tipo"], l["nome"], Path(l["pasta"])) for l in con.execute(
                "SELECT 'o nicho' AS tipo, nome, pasta FROM nicho UNION ALL SELECT 'o canal', nome, pasta FROM canal")]
            for tipo, outro, onde in no_painel:
                if se_sobrepoem(pasta, onde):  # nicho dentro de canal, nicho que engole outro nicho ou coisa do outro perfil
                    raise HTTPException(409, f"Essa pasta já está no painel: é {tipo} {outro} ou está junto dele ({onde}). "
                                             "Para usar esse nicho, clique nele no Estúdio.")
            try:
                nicho_id = adotar_nicho(con, perfil_id, pasta, nome, pedido.descricao)
            except JaENicho as e:
                raise HTTPException(409, str(e)) from e
            except ERROS_DE_PASTA as e:
                raise erro_de_pasta(e) from e
        return Nicho(id=nicho_id, nome=nome, pasta=str(pasta), adotada=True)

    @r.put("/canais/{canal_id}/tema-do-mapa", response_model=Canal)
    def mudar_tema_do_mapa(canal_id: int, pedido: TemaDoMapa):
        """Tarefa 53: o visual do mapa do canal (pergaminho ilustrado ou satélite realista). Vale do próximo quadro-chave
        em diante; os vídeos já desenhados ficam como estão."""
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
            if not linha:
                raise HTTPException(404, "Canal não encontrado.")
            if linha["estilo"] != "mapa":
                raise HTTPException(400, "O visual do mapa é só do estilo mapa ilustrado.")
            con.execute("UPDATE canal SET tema_mapa = ? WHERE id = ?", (pedido.tema, canal_id))
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
        return _canal(linha)

    @r.put("/canais/{canal_id}/historia", response_model=Canal)
    def mudar_modo_historia(canal_id: int, pedido: ModoHistoria):
        """Tarefa 115: o modo história do Atlas 2.0 (o molde do Isso Virou História). Vale do próximo quadro-chave em
        diante, só nos vídeos do canal no Atlas 2.0; os vídeos já desenhados ficam como estão."""
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
            if not linha:
                raise HTTPException(404, "Canal não encontrado.")
            if linha["estilo"] != "mapa":
                raise HTTPException(400, "O modo história é do estilo mapa ilustrado, no Atlas 2.0.")
            con.execute("UPDATE canal SET historia = ? WHERE id = ?", (1 if pedido.ligado else 0, canal_id))
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
        return _canal(linha)

    @r.put("/canais/{canal_id}/duracao-do-short", response_model=Canal)
    def mudar_duracao_do_short(canal_id: int, pedido: DuracaoDoShort):
        """Tarefa 58: o limite do Short do canal (1 minuto, o padrão, ou 1 minuto e meio). Vale do próximo roteiro em
        diante; os roteiros já escritos ficam como estão."""
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
            if not linha:
                raise HTTPException(404, "Canal não encontrado.")
            if linha["formato"] != "vertical":
                raise HTTPException(400, "A duração do Short é só do canal vertical.")
            con.execute("UPDATE canal SET duracao_short = ? WHERE id = ?", (pedido.segundos, canal_id))
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
        return _canal(linha)

    @r.put("/canais/{canal_id}/tipo-imagem", response_model=Canal)
    def mudar_tipo_de_imagem(canal_id: int, pedido: TipoDoCanal):
        """Tarefa 14: o tipo único das imagens do documentário (para o canal criado antes de o painel pedir)."""
        with ctx.banco.conexao() as con:
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
            if not linha:
                raise HTTPException(404, "Canal não encontrado.")
            if linha["estilo"] != "documentario":
                raise HTTPException(400, "O tipo de imagem é só do estilo documentário.")
            con.execute("UPDATE canal SET tipo_imagem = ? WHERE id = ?", (pedido.tipo_imagem, canal_id))
            linha = con.execute("SELECT * FROM canal WHERE id = ?", (canal_id,)).fetchone()
        manifesto = Path(linha["pasta"]) / "canal.json"
        try:
            dados = json.loads(manifesto.read_text(encoding="utf-8"))
            manifesto.write_text(json.dumps({**dados, "tipo_imagem": pedido.tipo_imagem}, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
        except (OSError, ValueError):
            pass  # o manifesto só descreve a pasta: o banco é que vale
        return _canal(linha)

    @r.post("/nichos/{nicho_id}/canais", response_model=Canal, status_code=201)
    def criar_canal(nicho_id: int, novo: CanalNovo):
        conferir_estilo(novo)
        with ctx.banco.conexao() as con:
            nicho = con.execute("SELECT * FROM nicho WHERE id = ?", (nicho_id,)).fetchone()
            if not nicho:
                raise HTTPException(404, "Nicho não encontrado.")
            try:
                canal_id, numero, pasta = novo_canal(con, nicho["id"], Path(nicho["pasta"]), novo.model_dump(exclude={"estudar"}))
            except ERROS_DE_PASTA as e:
                raise erro_de_pasta(e) from e
            ctx.etapas.criar_do_canal(con, canal_id)
        if novo.estudar:  # a 4 entra sozinha quando a 3 terminar
            ctx.etapas.rodar(next(e["id"] for e in ctx.etapas.do_canal(canal_id) if e["numero"] == 3))
        return Canal(id=canal_id, numero=numero, nome=novo.nome, pasta=str(pasta), canal_modelo=novo.canal_modelo,
                     formato=novo.formato, estilo=novo.estilo, voz=novo.voz, tipo_imagem=novo.tipo_imagem)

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
