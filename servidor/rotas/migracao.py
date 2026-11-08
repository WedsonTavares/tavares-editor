"""Trazer o Roma em Mapas da pasta Videos Dark Tavares (tarefa 15): uma vez por perfil, com a pasta escolhida pela janela."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from servidor import migracao
from servidor.estudio import normalizar
from servidor.rotas.estudio import ERROS_DE_PASTA, erro_de_pasta


class PedidoDeMigracao(BaseModel):
    origem: str


class SituacaoDaMigracao(BaseModel):
    feita: bool
    oferecer: bool  # o cartão aparece só no perfil do Wedson e só enquanto não foi trazido
    trazido_em: str | None = None
    relatorio: str | None = None
    sugestao: str | None = None  # onde a janela de pastas abre: a Videos Dark Tavares da Área de Trabalho, se existir


class ResultadoDaMigracao(BaseModel):
    canal_id: int
    video_id: int
    arquivos: int
    pasta: str      # a pasta do canal
    relatorio: str
    aviso: str | None = None  # o que você precisa saber (o canal vazio que recebeu o Short 01, por exemplo)


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["migracao"])

    def perfil_ou_404(con, perfil_id: int):
        perfil = con.execute("SELECT * FROM perfil WHERE id = ?", (perfil_id,)).fetchone()
        if not perfil:
            raise HTTPException(404, "Perfil não encontrado.")
        return perfil

    @r.get("/perfis/{perfil_id}/trazer-roma-em-mapas", response_model=SituacaoDaMigracao)
    def situacao(perfil_id: int):
        with ctx.banco.conexao() as con:
            perfil = perfil_ou_404(con, perfil_id)
            feito = migracao.ja_trazido(con, perfil_id)
        if not feito:
            sugestao = ctx.sistema.area_de_trabalho() / "Videos Dark Tavares"
            return SituacaoDaMigracao(feita=False, oferecer=migracao.e_do_dono(perfil),
                                      sugestao=str(sugestao) if sugestao.is_dir() else None)
        manifesto, pasta = feito
        return SituacaoDaMigracao(feita=True, oferecer=False, trazido_em=manifesto["trazido_em"],
                                  relatorio=str(pasta / migracao.RELATORIO))

    @r.post("/perfis/{perfil_id}/trazer-roma-em-mapas", response_model=ResultadoDaMigracao, status_code=201)
    def trazer(perfil_id: int, pedido: PedidoDeMigracao):
        origem = normalizar(pedido.origem)
        if origem not in ctx.pastas_escolhidas:
            raise HTTPException(403, "Escolha a pasta pela janela de pastas.")
        with ctx.banco.conexao() as con:
            perfil = perfil_ou_404(con, perfil_id)
            try:
                return migracao.trazer(con, ctx.etapas, perfil, origem)
            except migracao.NaoEDoPerfil as e:
                raise HTTPException(403, str(e)) from e
            except migracao.OrigemErrada as e:
                raise HTTPException(400, str(e)) from e
            except (migracao.JaTrazido, migracao.CanalFeitoAMao, migracao.FalhaNaCopia) as e:
                raise HTTPException(409, str(e)) from e
            except ERROS_DE_PASTA as e:
                raise erro_de_pasta(e) from e

    return r
