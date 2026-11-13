"""13/11, o estudo de SEO do Lupa no Mapa (SEO-YouTube-Lupa-no-Mapa-Completo.md, na pasta do estúdio) e o pedido do
Wedson: "quero criar um ritmo para que, quando criar um novo nicho ou atualizar esse, ele crie o pacote visando essa
estratégia; vai variar conforme o nicho, mas pode replicar a estratégia e o modo de pensar".

Cada canal ganha uma ficha de SEO (seo-do-canal.json, na pasta do canal): a frase do canal e a linha de inscrição, iguais
palavra por palavra em todo vídeo, as 4 tags fixas, os pilares (playlist e tag) e a configuração do envio. O primeiro
pacote de um canal sem ficha a cria, e os seguintes seguem ela. O painel confere a descrição, as hashtags e as tags pela
ficha e, se faltar algo, pede a correção uma vez, na mesma conversa (o pacote nunca é barrado por isso)."""
import json
from pathlib import Path

import pytest

from servidor import ficha_de_seo, pacote
from tests.servidor.apoio import FICHA_DE_TESTE, PACOTE_NA_FICHA, ClaudeFalso, ConferenteFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar
from tests.servidor.test_pacote import ate_o_pacote

FICHA = ficha_de_seo.Ficha.model_validate(FICHA_DE_TESTE)


def painel(tmp_path, *cenarios):
    claude = ClaudeFalso(cenarios=["escreve", "projeto", *cenarios])
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), conferente=ConferenteFalso())
    return app, claude


def canal_da(video) -> Path:
    return Path(video["pasta"]).parent.parent


def test_o_primeiro_pacote_de_um_canal_cria_a_ficha(tmp_path):
    app, claude = painel(tmp_path, "pacote_cria_ficha")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")

    pedido = claude.chamadas[2].texto
    assert "ainda não tem a ficha de SEO" in pedido and '"frase_do_canal"' in pedido
    ficha = ficha_de_seo.ler(canal_da(video))
    assert ficha is not None and ficha.frase_do_canal == FICHA_DE_TESTE["frase_do_canal"]
    assert ficha.tags_fixas == FICHA_DE_TESTE["tags_fixas"] and [p.nome for p in ficha.pilares] == ["Batalhas", "Engenharia"]


def test_com_a_ficha_o_pacote_segue_ela_e_os_lembretes_dizem_o_envio(tmp_path):
    app, claude = painel(tmp_path, "pacote_segue_ficha")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path, antes_do_pacote=lambda v: ficha_de_seo.gravar(canal_da(v), FICHA))
        esperar(c, video, 11, "concluida")
        pronto = c.get(f"/api/videos/{video['id']}/pacote").json()

    pedido = claude.chamadas[2].texto
    assert FICHA_DE_TESTE["frase_do_canal"] in pedido and FICHA_DE_TESTE["linha_de_inscricao"] in pedido
    assert "Batalhas de Roma" in pedido and "ainda não tem a ficha" not in pedido
    assert len(claude.chamadas) == 3  # o pacote certo não pede correção
    assert pronto["pilar"] == "Batalhas" and pronto["playlist"] == "Batalhas de Roma"
    assert any("Educação" in l and "Português (Brasil)" in l and "crianças" in l for l in pronto["lembretes"])
    assert any("Batalhas de Roma" in l for l in pronto["lembretes"])


def test_o_pacote_fora_da_ficha_volta_ao_claude_uma_vez(tmp_path):
    app, claude = painel(tmp_path, "pacote", "corrige_seo")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path, antes_do_pacote=lambda v: ficha_de_seo.gravar(canal_da(v), FICHA))
        esperar(c, video, 11, "concluida")
        pronto = c.get(f"/api/videos/{video['id']}/pacote").json()

    correcao = claude.chamadas[3]
    assert correcao.sessao == "sessao-3" and "frase do canal" in correcao.texto and "tags fixas" in correcao.texto
    assert "sem passar pela humanizer" in correcao.texto  # a frase e a linha da ficha ficam como estão
    assert FICHA_DE_TESTE["frase_do_canal"] in pronto["descricao"]


def test_o_pacote_que_continua_fora_da_ficha_segue_com_aviso(tmp_path):
    app, claude = painel(tmp_path, "pacote")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path, antes_do_pacote=lambda v: ficha_de_seo.gravar(canal_da(v), FICHA))
        esperar(c, video, 11, "concluida")
        pronto = c.get(f"/api/videos/{video['id']}/pacote").json()

    assert len(claude.chamadas) == 4 and pronto["titulo"] == "Como Roma acabou com os piratas em 3 meses?"
    log = "\n".join(l.read_text(encoding="utf-8") for l in (Path(video["pasta"]) / "logs").glob("11-*.log"))
    assert "Aviso: o pacote ficou fora da ficha de SEO" in log


def test_o_pacote_na_ficha_nao_tem_problema():
    assert ficha_de_seo.problemas(PACOTE_NA_FICHA, FICHA, vertical=True) == []


@pytest.mark.parametrize("mudanca, trecho", [
    ({"descricao": PACOTE_NA_FICHA["descricao"].replace("No Roma em Mapas, a história", "No Roma em Mapas, as histórias")}, "frase do canal"),
    ({"descricao": PACOTE_NA_FICHA["descricao"].replace("Inscreva-se", "Assine")}, "linha de inscrição"),
    ({"descricao": PACOTE_NA_FICHA["descricao"].replace("Fontes:", "Referências:")}, "Fontes:"),
    ({"descricao": PACOTE_NA_FICHA["descricao"] + "\n\nMapa: NASA"}, "última linha"),
    ({"descricao": PACOTE_NA_FICHA["descricao"].replace("#pompeu", "#Pompeu")}, "minúsculas"),
    ({"descricao": PACOTE_NA_FICHA["descricao"].replace("#roma", "#história")}, "sem acento"),
    ({"descricao": PACOTE_NA_FICHA["descricao"].replace("#shorts #piratas", "#piratas #shorts")}, "#shorts"),
    ({"descricao": PACOTE_NA_FICHA["descricao"].replace("#shorts #piratas #pompeu #roma", "#shorts #piratas")}, "de 3 a 5"),
    ({"tags": [t for t in PACOTE_NA_FICHA["tags"] if t != "império romano"]}, "império romano"),
    ({"tags": PACOTE_NA_FICHA["tags"][:6] + ["Roma em Mapas"]}, "de 8 a 15"),
    ({"tags": PACOTE_NA_FICHA["tags"] + ["uma tag bem comprida sobre roma " * 3] * 4}, "500"),
    ({"titulo": "Piratas de Roma #shorts"}, "hashtag"),
    ({"pilar": "Culinária"}, "pilar"),
])
def test_cada_regra_da_ficha(mudanca, trecho):
    problemas = ficha_de_seo.problemas({**PACOTE_NA_FICHA, **mudanca}, FICHA, vertical=True)

    assert any(trecho in p for p in problemas), problemas


def test_o_pacote_antigo_sem_pilar_continua_valendo(tmp_path):
    (tmp_path / pacote.ARQUIVO).write_text(json.dumps({"titulo": "t", "descricao": "d", "tags": ["a"]}), encoding="utf-8")

    p = pacote.ler(tmp_path)

    assert p.pilar == "" and p.video_relacionado == ""
