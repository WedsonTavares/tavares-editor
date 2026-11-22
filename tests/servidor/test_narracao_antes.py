"""Tarefa 121, o roteiro numerado e a narração antes do quadro-chave (pedido do Wedson em 17/11): "quando criar o
roteiro, já crie com o número ali de S1, S2, S3 [...] depois é só narrar com a S1, S2, S3 uma por uma"; "talvez colocar a
narração antes da criação de quadros? assim já sabe exatamente quanto tempo deu?"; e "a questão aqui é criar antes para
otimizar o tempo, as pausas, deixar tudo muito organizado e prontinho para ser linkado quando tiver na montagem".

Só no vídeo de pauta do Atlas novo (o Lupa no Mapa): o roteiro sai em linhas S01, S02...; a narração vem logo depois,
frase por frase; o quadro-chave vem depois dela, com as cenas iguais às do roteiro e o tempo real de cada fala."""
import json
import sqlite3
from pathlib import Path

import pytest

from servidor import narracao_antes, tempo_de_fala
from tests.servidor.apoio import ClaudeFalso, MotorFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, etapa, rodar_roteiro

VOZ = {"id": "a1b2c3d4", "nome": "Dini", "idioma": "pt"}

ROTEIRO = """# Roteiro: Noruega

## Embalagem

Título: Se o Brasil invadisse a Noruega, quem lutaria por ela?
Palavra-chave: se o Brasil invadisse a Noruega

## Roteiro

S01: Se o Brasil invadisse a Noruega, quem lutaria por ela?

S02: O Brasil tem uns trezentos e sessenta mil militares.

S03: Em mil novecentos e quarenta,

S04: o Blücher subiu o fiorde de Oslo.

## Pronúncia

- Blücher: Blíkher
- Oscarsborg: Óscarsborg
"""

SEM_NUMERO = """# Roteiro: X

## Embalagem

Título: X

## Roteiro

O Brasil tem muitos militares. A Noruega tem poucos.

Em mil novecentos e quarenta, o Blücher afundou.

## Fontes

- https://exemplo.org
"""


# ----------------------------------------------------------------- o roteiro numerado
def test_as_linhas_s_sao_as_frases_e_a_pronuncia_fica_fora_da_fala():
    falas = narracao_antes.falas(ROTEIRO)

    assert [cid for cid, _fala in falas] == ["S01", "S02", "S03", "S04"]
    assert falas[2] == ("S03", "Em mil novecentos e quarenta,")
    assert narracao_antes.pronuncia(ROTEIRO) == {"Blücher": "Blíkher", "Oscarsborg": "Óscarsborg"}
    assert narracao_antes.numerar(ROTEIRO) is None  # já está em ordem: fica como está
    # o tempo conta só as linhas S (nem a Embalagem, nem a Pronúncia, nem o "S01:")
    assert tempo_de_fala.segundos_do_roteiro(ROTEIRO) == pytest.approx(
        tempo_de_fala.segundos_dos_trechos([fala for _cid, fala in falas]))


def test_o_painel_numera_o_roteiro_que_veio_sem_numero():
    novo = narracao_antes.numerar(SEM_NUMERO)

    assert ("## Roteiro\n\nS01: O Brasil tem muitos militares.\n\nS02: A Noruega tem poucos.\n\n"
            "S03: Em mil novecentos e quarenta, o Blücher afundou.\n\n## Fontes") in novo  # a data fica com a frase
    assert "## Embalagem\n\nTítulo: X" in novo and "- https://exemplo.org" in novo
    assert narracao_antes.falas(novo) == narracao_antes.falas(SEM_NUMERO)  # a mesma divisão, agora escrita


def test_a_data_fica_na_frase_dela_e_a_frase_entre_aspas_fica_inteira():
    """17/11, o roteiro do vídeo 11 do Lupa no Mapa: a divisão do quadro-chave partia "trezentos e sessenta mil militares,"
    e "cinquenta anos e eram alemães," como se fossem datas, e cortava a frase do Eriksen no meio das aspas. 22/11, o vídeo
    20 (a Pangeia): a data sozinha ("Há uns cem milhões de anos,") era narrada com o tom de fim de frase e uma pausa
    longa; o Wedson escolheu a data na mesma linha da frase."""
    falas = ["O Brasil tem uns trezentos e sessenta mil militares, mais de dez vezes os da Noruega.",
             "Os canhões dele tinham quase cinquenta anos e eram alemães, da Krupp.",
             'Ele disse: "Ou eu ganho uma medalha, ou vou à corte marcial. Fogo!"',
             "Em mil novecentos e quarenta e cinco, o rei voltou.", "Dois meses depois, a Noruega caiu."]

    assert narracao_antes.trechos_da_voz(falas) == [
        "O Brasil tem uns trezentos e sessenta mil militares, mais de dez vezes os da Noruega.",
        "Os canhões dele tinham quase cinquenta anos e eram alemães, da Krupp.",
        'Ele disse: "Ou eu ganho uma medalha, ou vou à corte marcial. Fogo!"',
        "Em mil novecentos e quarenta e cinco, o rei voltou.", "Dois meses depois, a Noruega caiu."]


def test_o_pedido_do_roteiro_poe_a_data_na_mesma_linha_da_frase():
    regra = narracao_antes.NUMERACAO_DO_ROTEIRO
    assert "na mesma linha da frase dela" in regra and "numa linha só dela, terminando em vírgula" not in regra


def test_o_numero_que_pulou_e_refeito_na_ordem():
    pulado = ROTEIRO.replace("S03:", "S05:").replace("S04:", "S09:")

    novo = narracao_antes.numerar(pulado)

    assert [cid for cid, _fala in tempo_de_fala.linhas_numeradas(novo)] == ["S01", "S02", "S03", "S04"]
    assert "S04: o Blücher subiu o fiorde de Oslo." in novo


def test_cada_linha_tem_o_tempo_dela_com_a_pausa_do_molde():
    tempos = narracao_antes.tempos(ROTEIRO)

    assert [cid for cid, _fala, _s in tempos] == ["S01", "S02", "S03", "S04"]
    pergunta, data = tempos[0][2], tempos[2][2]
    from servidor.projeto_mapa import PAUSA_DEPOIS_DA_DATA, PAUSA_DEPOIS_DA_PERGUNTA
    assert pergunta == pytest.approx(tempo_de_fala.silabas(tempos[0][1]) * tempo_de_fala.SEGUNDOS_POR_SILABA + PAUSA_DEPOIS_DA_PERGUNTA)
    assert data == pytest.approx(tempo_de_fala.silabas(tempos[2][1]) * tempo_de_fala.SEGUNDOS_POR_SILABA + PAUSA_DEPOIS_DA_DATA)


def test_o_projeto_da_narracao_tem_as_frases_as_pausas_a_voz_e_a_pronuncia():
    projeto = narracao_antes.projeto_da_narracao(ROTEIRO, VOZ, {"titulo": "Noruega", "historia": True})

    assert [(c["id"], c["fala"]) for c in projeto["cenas"]] == narracao_antes.falas(ROTEIRO)
    from servidor.projeto_mapa import PAUSA_DEPOIS_DA_DATA, PAUSA_DEPOIS_DA_PERGUNTA
    assert projeto["cenas"][0]["pausa_depois"] == PAUSA_DEPOIS_DA_PERGUNTA and projeto["cenas"][2]["pausa_depois"] == PAUSA_DEPOIS_DA_DATA
    assert projeto["voz"] == VOZ and projeto["pronuncia"]["Blücher"] == "Blíkher" and projeto["historia"] is True


def test_o_quadro_chave_nao_divide_nem_junta_nem_muda_a_fala():
    falas = narracao_antes.falas(ROTEIRO)
    certo = {"cenas": [{"id": cid, "texto": fala.replace("mil novecentos e quarenta", "1940"), "fala": fala}
                       for cid, fala in falas]}
    juntas = {"cenas": certo["cenas"][:2] + [{"id": "S03", "fala": "Em mil novecentos e quarenta, o Blücher subiu."}]}
    mudou = {"cenas": [dict(c) for c in certo["cenas"]]}
    mudou["cenas"][1]["fala"] = "O Brasil tem muitos militares."

    assert narracao_antes.cenas_diferentes(certo, falas) == []  # a legenda com algarismos vale
    assert "uma por linha" in narracao_antes.cenas_diferentes(juntas, falas)[0]
    assert narracao_antes.cenas_diferentes(mudou, falas) == [
        'a cena S02 mudou a fala: ela tem de ser "O Brasil tem uns trezentos e sessenta mil militares."']


# ----------------------------------------------------------------- a ordem das etapas
def canal_no_atlas_novo(c, tmp_path) -> dict:
    canal = criar_canal(c, tmp_path)
    assert c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas2"}).status_code == 200
    return canal


def ordem(c, video) -> list[tuple[int, str]]:
    return [(e["numero"], e["chave"]) for e in c.get(f"/api/videos/{video['id']}/etapas").json()]


def test_o_video_novo_do_atlas_novo_narra_antes_do_quadro_chave(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_atlas_novo(c, tmp_path)
        novo = criar_video(c, canal)
        assert c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"}).status_code == 200
        no_atlas_antigo = criar_video(c, canal, "Outro")

        assert ordem(c, novo)[:4] == [(6, "roteiro"), (7, "narracao"), (8, "quadro-chave"), (9, "montagem")]
        assert ordem(c, no_atlas_antigo)[:4] == [(6, "roteiro"), (7, "quadro-chave"), (8, "narracao"), (9, "montagem")]
        # a tela põe a aba Narração logo depois do Roteiro só no vídeo narrado antes
        assert novo["narra_antes"] is True and no_atlas_antigo["narra_antes"] is False
        lista = {v["id"]: v["narra_antes"] for v in c.get(f"/api/canais/{canal['id']}/videos").json()}
        assert lista == {novo["id"]: True, no_atlas_antigo["id"]: False}


def test_o_video_parado_no_roteiro_passa_para_a_ordem_nova_quando_o_painel_abre(tmp_path):
    """17/11, o vídeo 11 do Lupa no Mapa: criado antes da tarefa, ele ainda não tinha passado do roteiro."""
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_atlas_novo(c, tmp_path)
        parado, andou = criar_video(c, canal), criar_video(c, canal, "Andou")
    with sqlite3.connect(tmp_path / "dados" / "tavares.db") as con:  # como os vídeos de antes: o quadro-chave no 7
        for vid in (parado["id"], andou["id"]):
            con.execute("UPDATE etapa SET numero = -1 WHERE alvo_tipo = 'video' AND alvo_id = ? AND chave = 'narracao'", (vid,))
            con.execute("UPDATE etapa SET numero = 7 WHERE alvo_tipo = 'video' AND alvo_id = ? AND chave = 'quadro-chave'", (vid,))
            con.execute("UPDATE etapa SET numero = 8 WHERE alvo_tipo = 'video' AND alvo_id = ? AND chave = 'narracao'", (vid,))
    (Path(andou["pasta"]) / "projeto.json").write_text("{}", encoding="utf-8")  # este já tem o projeto do quadro-chave

    app, *_ = montar(tmp_path)  # o painel abre de novo
    with cliente(app) as c:
        assert ordem(c, parado)[1:3] == [(7, "narracao"), (8, "quadro-chave")]
        assert ordem(c, andou)[1:3] == [(7, "quadro-chave"), (8, "narracao")]
    assert "ordem nova" in (Path(parado["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


# ----------------------------------------------------------------- a narração antes e o quadro-chave depois
PROJETO_DO_QUADRO = {"titulo": "Noruega", "cenas": [
    {"id": "S01", "texto": "Texto do roteiro.", "fala": "Texto do roteiro.", "camera": [10.7, 59.9, 2.0], "elementos": []}]}


def ate_o_quadro_chave(c, tmp_path) -> dict:
    """O roteiro aprovado, a voz confirmada, a narração ouvida e aprovada: o quadro-chave para esperando a aprovação."""
    video = criar_video(c, canal_no_atlas_novo(c, tmp_path))
    rodar_roteiro(c, video)
    c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
    narracao = esperar(c, video, 7, "pronta")
    assert narracao["chave"] == "narracao" and narracao["confirma_voz"] is True
    assert c.post(f"/api/etapas/{narracao['id']}/confirmar-voz", json={"voz": VOZ}).status_code == 200
    ouvir = esperar(c, video, 7, "esperando_aprovacao")
    assert "Ouça na aba Narração" in ouvir["mensagem"] and "segundos" in ouvir["mensagem"]
    assert not (Path(video["pasta"]) / "quadro-chave").exists()  # você ouve antes de existir desenho
    c.post(f"/api/etapas/{ouvir['id']}/aprovar")
    esperar(c, video, 8, "esperando_aprovacao", limite=15)
    return video


def test_a_narracao_vem_antes_e_o_quadro_chave_desenha_sobre_ela(tmp_path):
    """O pedido do quadro-chave manda pôr no "pronuncia" o nome que a voz lê errado: depois da narração, isso faria a
    montagem narrar de novo as frases com o nome (pergunta do Wedson, 17/11: "sem chance de fazer duas vezes?"). Na
    ordem nova, a pronúncia é a do roteiro, que a narração já usou."""
    com_pronuncia = {**PROJETO_DO_QUADRO, "pronuncia": {"roteiro": "rotêiro"}}
    claude = ClaudeFalso(cenarios=["escreve", "projeto"], projeto=com_pronuncia)
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso())
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

    pasta = Path(video["pasta"])
    pedido = next(ch.texto for ch in claude.chamadas if "foi narrado antes do quadro-chave" in ch.texto)
    assert "- S01" in pedido and "Texto do roteiro." in pedido and '"em": "S05:Mercator"' in pedido
    salvo = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
    assert [c["id"] for c in salvo["cenas"]] == ["S01"]
    assert salvo["voz"]["perfil"] == VOZ["id"]  # o Claude reescreveu sem a voz: fica a que narrou
    assert "pronuncia" not in salvo  # o roteiro não tinha pronúncia: a do quadro-chave não entra
    from servidor import conferencia
    assert conferencia.audio_velho(pasta, salvo) == []  # nenhuma frase para narrar de novo na montagem
    assert list((pasta / "versoes").glob("08-quadro-chave-*/projeto.json"))  # copiado, e não tirado da pasta
    assert (pasta / "audio" / "S01.wav").exists()


def test_o_quadro_chave_que_muda_as_cenas_volta_ao_claude(tmp_path):
    juntou = {"titulo": "Noruega", "cenas": [
        {"id": "S01", "texto": "Outra fala.", "fala": "Outra fala.", "camera": [10.7, 59.9, 2.0], "elementos": []}]}
    claude = ClaudeFalso(cenarios=["escreve", "projeto", "projeto"], projeto=juntou)
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso())
    with cliente(app) as c:
        video = criar_video(c, canal_no_atlas_novo(c, tmp_path))
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        c.post(f"/api/etapas/{esperar(c, video, 7, 'pronta')['id']}/confirmar-voz", json={"voz": VOZ})
        c.post(f"/api/etapas/{esperar(c, video, 7, 'esperando_aprovacao')['id']}/aprovar")
        falhou = esperar(c, video, 8, "falhou", limite=15)

    correcoes = [ch.texto for ch in claude.chamadas if "O painel conferiu o projeto.json e ele não serve" in ch.texto]
    assert correcoes and 'a cena S01 mudou a fala: ela tem de ser "Texto do roteiro."' in correcoes[0]
    assert "mudou a fala" in falhou["mensagem"]


def test_refazer_uma_frase_depois_do_quadro_chave_aprovado_so_remonta(tmp_path):
    claude = ClaudeFalso(cenarios=["escreve", "projeto"], projeto=PROJETO_DO_QUADRO)
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso())
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)
        c.post(f"/api/etapas/{etapa(c, video, 8)['id']}/aprovar")
        esperar(c, video, 9, "concluida", limite=15)
        esperar(c, video, 10, "esperando_aprovacao", limite=15)  # a 10 entra sozinha; com ela rodando, refazer espera

        assert c.post(f"/api/videos/{video['id']}/narracao/S01/refazer").status_code == 200
        refeita = esperar(c, video, 7, "esperando_aprovacao")
        assert etapa(c, video, 8)["estado"] == "concluida"  # o quadro-chave segue a palavra: fica aprovado
        c.post(f"/api/etapas/{refeita['id']}/aprovar")

        esperar(c, video, 9, "concluida", limite=15)
        assert etapa(c, video, 8)["estado"] == "concluida"
