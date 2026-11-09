"""Apagar do painel o nicho, o canal ou o vídeo criado errado (pedido do Wedson em 08/11).

A tela sempre confirma antes. A pasta vai para a Lixeira (dá para recuperar) ou fica onde está; a de um nicho que já era
sua antes do painel ("pasta que já existe") nunca vai para a Lixeira. Com uma etapa rodando, espera; o que estava só
esperando na fila sai junto.
"""
from pathlib import Path

from fastapi import APIRouter, HTTPException

from servidor import derivados
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from servidor.estudio import dentro_de
from servidor.rotas.sistema import pastas_do_painel


class Removidos(BaseModel):
    nichos: int = 0
    canais: int = 0
    videos: int = 0


class Apagado(BaseModel):
    removidos: Removidos
    pasta: str             # "lixeira", "mantida" (você pediu) ou "sua" (a pasta já era sua: ficou onde estava)
    aviso: str | None = None


def rotas(ctx) -> APIRouter:
    r = APIRouter(prefix="/api", tags=["apagar"])

    def tirar_do_banco(con, nichos: list[int], canais: list[int], videos: list[int]) -> None:
        marcas = lambda ids: ",".join("?" * len(ids)) or "NULL"  # noqa: E731
        etapas = [e["id"] for e in con.execute(f"SELECT id FROM etapa WHERE alvo_tipo = 'video' AND alvo_id IN ({marcas(videos)})", videos)]
        etapas += [e["id"] for e in con.execute(f"SELECT id FROM etapa WHERE alvo_tipo = 'canal' AND alvo_id IN ({marcas(canais)})", canais)]
        rodando = con.execute(f"SELECT e.nome FROM item_fila i JOIN etapa e ON e.id = i.etapa_id WHERE i.estado = 'rodando' "
                              f"AND i.etapa_id IN ({marcas(etapas)})", etapas).fetchone()
        if rodando:
            raise HTTPException(409, f"Espere a etapa {rodando['nome']} terminar (ou pause a fila) antes de apagar.")
        con.execute(f"DELETE FROM item_fila WHERE etapa_id IN ({marcas(etapas)})", etapas)
        con.execute(f"DELETE FROM etapa WHERE id IN ({marcas(etapas)})", etapas)
        con.execute(f"DELETE FROM video WHERE id IN ({marcas(videos)})", videos)
        con.execute(f"DELETE FROM pesquisa WHERE nicho_id IN ({marcas(nichos)})", nichos)
        con.execute(f"DELETE FROM canal WHERE id IN ({marcas(canais)})", canais)
        con.execute(f"DELETE FROM nicho WHERE id IN ({marcas(nichos)})", nichos)

    async def apagar(nichos: list[dict], canais: list[dict], videos: list[dict], pastas: list[Path], sua: bool, lixeira: bool) -> Apagado:
        permitidas_antes = pastas_do_painel(ctx)  # antes de tirar do banco: o nicho fora do estúdio ainda conta
        with ctx.banco.conexao() as con:
            tirar_do_banco(con, [n["id"] for n in nichos], [c["id"] for c in canais], [v["id"] for v in videos])
        removidos = Removidos(nichos=len(nichos), canais=len(canais), videos=len(videos))
        if not lixeira:
            return Apagado(removidos=removidos, pasta="mantida")
        aviso = None
        for pasta in pastas:
            if not pasta.exists():
                continue
            if not dentro_de(pasta, permitidas_antes):
                aviso = f"A pasta {pasta} ficou onde estava: ela não é do estúdio."
                continue
            try:
                await run_in_threadpool(ctx.sistema.mandar_para_lixeira, pasta)
            except Exception as e:  # noqa: BLE001 (o painel já tirou do banco: a pasta só não foi para a Lixeira)
                aviso = f"Não consegui mandar {pasta} para a Lixeira ({e}). Ela ficou onde estava; apague pelo Explorer se quiser."
        return Apagado(removidos=removidos, pasta="sua" if sua else "lixeira", aviso=aviso)

    def linhas(sql: str, params: tuple) -> list[dict]:
        with ctx.banco.conexao() as con:
            return [dict(l) for l in con.execute(sql, params)]

    @r.delete("/videos/{video_id}", response_model=Apagado)
    async def apagar_video(video_id: int, lixeira: bool = True):
        videos = linhas("SELECT * FROM video WHERE id = ?", (video_id,))
        with ctx.banco.conexao() as con:
            filhos = derivados.cortes_verticais_de(con, video_id)
        if filhos and lixeira:  # tarefa 24: os cortes verticais usam o material deste vídeo (sem a Lixeira, a pasta fica)
            numeros = ", ".join(f"{f['numero']:02d}" for f in filhos)
            raise HTTPException(409, f"Os cortes verticais ({numeros}) usam o material deste vídeo. Apague esses vídeos antes.")
        if not videos:
            raise HTTPException(404, "Vídeo não encontrado.")
        return await apagar([], [], videos, [Path(videos[0]["pasta"])], False, lixeira)

    @r.delete("/canais/{canal_id}", response_model=Apagado)
    async def apagar_canal(canal_id: int, lixeira: bool = True):
        canais = linhas("SELECT * FROM canal WHERE id = ?", (canal_id,))
        if not canais:
            raise HTTPException(404, "Canal não encontrado.")
        videos = linhas("SELECT * FROM video WHERE canal_id = ?", (canal_id,))
        return await apagar([], canais, videos, [Path(canais[0]["pasta"])], False, lixeira)

    @r.delete("/nichos/{nicho_id}", response_model=Apagado)
    async def apagar_nicho(nicho_id: int, lixeira: bool = True):
        nichos = linhas("SELECT * FROM nicho WHERE id = ?", (nicho_id,))
        if not nichos:
            raise HTTPException(404, "Nicho não encontrado.")
        canais = linhas("SELECT * FROM canal WHERE nicho_id = ?", (nicho_id,))
        videos = [v for c in canais for v in linhas("SELECT * FROM video WHERE canal_id = ?", (c["id"],))]
        sua = bool(nichos[0]["adotada"])
        # da pasta que já era sua, só saem para a Lixeira os canais que o painel criou dentro dela
        pastas = [Path(c["pasta"]) for c in canais] if sua else [Path(nichos[0]["pasta"])]
        return await apagar(nichos, canais, videos, pastas, sua, lixeira)

    return r
