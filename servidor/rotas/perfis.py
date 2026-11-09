"""Perfis: quem está usando o painel, cada um com a sua pasta do estúdio."""
import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, field_validator

from servidor import banco_de_assets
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


class VideoDoAsset(BaseModel):
    id: int
    numero: int
    titulo: str
    canal: str = ""


class AssetDoBanco(BaseModel):
    """Tarefa 25: um item do banco de assets do perfil."""
    id: str
    tipo: str                  # imagem, foto ou musica
    nome: str                  # o nome original (o do Wikimedia, ou o do arquivo do material)
    origem: str
    licenca: str
    autor: str = ""
    pagina: str = ""
    tipo_imagem: str | None = None  # nas imagens do documentário: pintura, gravura ou foto (a trava do tipo único)
    apelidos: list[str] = []        # outros nomes do mesmo arquivo
    etiquetas: list[str]
    videos: list[VideoDoAsset]  # os vídeos que usaram
    adicionado_em: str | None = None


class EtiquetasDoAsset(BaseModel):
    etiquetas: list[str]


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

    # ------------------------------------------------------------------ tarefa 25: o banco de assets do perfil
    def estudio_ou_404(perfil_id: int) -> Path:
        with ctx.banco.conexao() as con:
            perfil = con.execute("SELECT pasta_estudio FROM perfil WHERE id = ?", (perfil_id,)).fetchone()
        if not perfil:
            raise HTTPException(404, "Perfil não encontrado.")
        return Path(perfil["pasta_estudio"])

    @r.get("/{perfil_id}/banco", response_model=list[AssetDoBanco])
    def buscar_no_banco(perfil_id: int, busca: str = "", tipo: str | None = None):
        """Busca por etiqueta, tema, nome, origem, licença ou canal que usou (sem acento); vazio, o banco inteiro."""
        try:
            return [AssetDoBanco(**i) for i in banco_de_assets.buscar(estudio_ou_404(perfil_id), busca, tipo, estrito=True)]
        except banco_de_assets.IndiceIlegivel as e:
            raise HTTPException(409, str(e)) from e

    @r.put("/{perfil_id}/banco/{asset_id}/etiquetas", response_model=AssetDoBanco)
    def etiquetar_no_banco(perfil_id: int, asset_id: str, novas: EtiquetasDoAsset):
        """A correção pela tela: as etiquetas do asset passam a ser estas."""
        estudio = estudio_ou_404(perfil_id)
        try:
            banco_de_assets.etiquetar(estudio, {asset_id: novas.etiquetas}, trocar=True)
            item = next((i for i in banco_de_assets.ler(estudio, estrito=True) if i["id"] == asset_id), None)
        except banco_de_assets.IndiceIlegivel as e:
            raise HTTPException(409, str(e)) from e
        if not item:
            raise HTTPException(404, "Esse asset não está mais no banco.")
        return AssetDoBanco(**item)

    @r.get("/{perfil_id}/banco/{asset_id}/arquivo")
    def arquivo_do_banco(perfil_id: int, asset_id: str):
        estudio = estudio_ou_404(perfil_id)
        item = next((i for i in banco_de_assets.ler(estudio) if i["id"] == asset_id), None)
        arquivo = banco_de_assets.arquivo(estudio, item) if item else None
        if not arquivo or not arquivo.is_file():
            raise HTTPException(404, "Esse asset não está mais no banco.")
        return FileResponse(arquivo)

    return r
