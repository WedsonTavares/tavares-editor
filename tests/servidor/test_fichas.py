"""Tarefa 40: as fichas prontas na pasta do nicho viram vídeos com um clique, e a aba Material diz o que falta.

Pedido do Wedson (09/11, nicho de jogos): o Claude do Cowork deixou 20 fichas de Shorts de GTA em pastas, e o painel não
mostrou nada. "Não era para fazer parecido com o de Roma, criar?" e "colocar informação dentro do editor: onde pegar, o
que fazer e por quê". Só complemento: o que já existe continua igual."""
from pathlib import Path

import pytest

from tests.servidor.apoio import cliente, montar
from tests.servidor.test_fila_e_roteiro import CANAL

ENQUETE = """# 12 · Adivinha quem joga GTA 6 primeiro 😳

|  |  |
|---|---|
| Título no YouTube | Adivinha quem joga GTA 6 primeiro 😳 |
| Título para digitar no painel | Adivinha quem joga GTA 6 primeiro |
| Formato | Enquete relâmpago (briefing 4) |
| Narração | não tem |
| Quando dá para fazer | JÁ DÁ PARA FAZER: os 5 cartões estão prontos. |

## Texto na tela

| Arquivo | Quando aparece |
|---|---|
| cartao_1.png | a pergunta |
| cartao_2.png | a opção 1 |

## O que gravar

| Arquivo | O que gravar |
|---|---|
| musicas/(uma batida curta).mp3 | uma batida curta da Biblioteca de Áudio do YouTube |
"""

FAILS = """# 17 · ESPERA O Nº 1 💀 TOP 5 FAILS

|  |  |
|---|---|
| Título para digitar no painel | Top 5 fails mais engraçados do GTA 5 |
| Formato | Top 5 |
| Quando dá para fazer | JÁ DÁ PARA FAZER, com gravações suas do GTA 5. |

## Texto na tela

| Arquivo | Quando aparece |
|---|---|
| texto_n3.png a texto_n1.png | o número de cada fail |

## Narração (para o VoiceStudio)

Gere no VoiceStudio com a voz IA e salve como `material/audios/narracao.wav`.

## O que gravar

| Arquivo | O que gravar |
|---|---|
| gravacoes/fail_1.mp4 | o melhor fail |
| gravacoes/fail_2.mp4 a fail_3.mp4 | os outros, do melhor para o mais fraco |
| gravacoes/par1_gta5.mp4 e par1_gta6.mp4 | a mesma rua nos dois jogos |
"""


@pytest.fixture
def nicho_com_fichas(tmp_path) -> Path:
    """Como o Cowork entregou: as fichas numa subpasta do nicho, cada uma com pauta.md e material/."""
    nicho = tmp_path / "Nicho 3 - Jogos"
    ranking = nicho / "GTA" / "Vídeos (ranking)"
    for nome, pauta, fotos in (("12 - Quem joga GTA 6 primeiro (enquete)", ENQUETE, ["cartao_1.png", "cartao_2.png"]),
                               ("17 - Top 5 fails do GTA 5", FAILS, ["texto_n1.png"])):
        pasta = ranking / nome
        for tipo in ("gravacoes", "audios", "fotos", "musicas"):
            (pasta / "material" / tipo).mkdir(parents=True)
        (pasta / "pauta.md").write_text(pauta, encoding="utf-8")
        for foto in fotos:
            (pasta / "material" / "fotos" / foto).write_bytes(b"\x89PNG" + foto.encode())
    skill = nicho / "GTA" / "_Para o canal" / "skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("# Skill do canal de GTA\n\nRegras.\n", encoding="utf-8")
    (skill / "historico.json").write_text('[{"versao": 1, "data": "2026-11-09T21:53", "mudancas": "Primeira."}]',
                                          encoding="utf-8")
    return nicho


def canal_no_nicho(c, sistema, tmp_path, nicho: Path) -> dict:
    """O nicho adotado pela janela de pastas ("Pasta que já existe") e um canal nele."""
    perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
    sistema.pasta_para_escolher = nicho
    c.post("/api/sistema/escolher-pasta", json={})
    n = c.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(nicho)})
    assert n.status_code in (200, 201), n.text
    canal = c.post(f"/api/nichos/{n.json()['id']}/canais", json={**CANAL, "nome": "Missão Paralela"})
    assert canal.status_code == 201, canal.text
    return canal.json()


def test_o_canal_mostra_as_fichas_do_nicho_como_pautas(tmp_path, nicho_com_fichas):
    app, sistema, _ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_nicho(c, sistema, tmp_path, nicho_com_fichas)
        fichas = c.get(f"/api/canais/{canal['id']}/fichas").json()

    assert [(f["numero"], f["titulo"]) for f in fichas] == [
        (12, "Adivinha quem joga GTA 6 primeiro"), (17, "Top 5 fails mais engraçados do GTA 5")]
    enquete = fichas[0]
    assert enquete["id"] == "GTA/Vídeos (ranking)/12 - Quem joga GTA 6 primeiro (enquete)"
    assert enquete["formato"] == "Enquete relâmpago (briefing 4)"
    assert enquete["quando"].startswith("JÁ DÁ PARA FAZER")
    assert enquete["video_id"] is None
    assert (enquete["tem"], enquete["pede"]) == (2, 3)  # os 2 cartões; falta a música


ENQUETE_ID = "GTA/Vídeos (ranking)/12 - Quem joga GTA 6 primeiro (enquete)"


def test_criar_pela_ficha_traz_a_pauta_e_o_material_sem_mexer_na_ficha(tmp_path, nicho_com_fichas):
    app, sistema, _ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_nicho(c, sistema, tmp_path, nicho_com_fichas)
        r = c.post(f"/api/canais/{canal['id']}/videos", json={"ficha": ENQUETE_ID})
        de_novo = c.post(f"/api/canais/{canal['id']}/videos", json={"ficha": ENQUETE_ID})
        fora = c.post(f"/api/canais/{canal['id']}/videos", json={"ficha": "../../fora"})
        fichas = c.get(f"/api/canais/{canal['id']}/fichas").json()

    assert r.status_code == 201, r.text
    video = r.json()
    assert (video["titulo"], video["jeito"]) == ("Adivinha quem joga GTA 6 primeiro", "material")
    pasta = Path(video["pasta"])
    ficha = nicho_com_fichas / ENQUETE_ID
    assert (pasta / "pauta.md").read_text(encoding="utf-8") == ENQUETE
    assert sorted(a.name for a in (pasta / "material" / "fotos").iterdir()) == ["cartao_1.png", "cartao_2.png"]
    assert (pasta / "material" / "fotos" / "cartao_1.png").read_bytes() == (ficha / "material" / "fotos" / "cartao_1.png").read_bytes()
    assert sorted(a.name for a in (ficha / "material" / "fotos").iterdir()) == ["cartao_1.png", "cartao_2.png"]  # a ficha fica
    assert de_novo.status_code == 409 and "vídeo 01" in de_novo.json()["detail"]
    assert fora.status_code == 404
    assert fichas[0]["video_id"] == video["id"] and fichas[0]["video"] == "vídeo 01 do Missão Paralela"
    assert fichas[1]["video_id"] is None


def test_video_feito_antes_com_a_pauta_copiada_conta_como_feito(tmp_path, nicho_com_fichas):
    """O vídeo 01 do Wedson (09/11) nasceu pelo "Com o meu material", com o pauta.md copiado da ficha 12 à mão."""
    app, sistema, _ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_nicho(c, sistema, tmp_path, nicho_com_fichas)
        video = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Adivinha quem joga GTA 6 primeiro", "jeito": "material"}).json()
        (Path(video["pasta"]) / "pauta.md").write_text(ENQUETE, encoding="utf-8")
        fichas = c.get(f"/api/canais/{canal['id']}/fichas").json()

    assert fichas[0]["video_id"] == video["id"]


FAILS_ID = "GTA/Vídeos (ranking)/17 - Top 5 fails do GTA 5"


def test_a_aba_material_lista_o_que_a_ficha_pede_e_traz_o_que_foi_gravado_depois(tmp_path, nicho_com_fichas):
    app, sistema, _ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_nicho(c, sistema, tmp_path, nicho_com_fichas)
        video = c.post(f"/api/canais/{canal['id']}/videos", json={"ficha": FAILS_ID}).json()
        antes = c.get(f"/api/videos/{video['id']}/ficha").json()
        # o Wedson grava o primeiro fail e salva na pasta da ficha, como o LEIA-ME do Cowork mandava
        (nicho_com_fichas / FAILS_ID / "material" / "gravacoes" / "fail_1.mp4").write_bytes(b"fail")
        gravado = c.get(f"/api/videos/{video['id']}/ficha").json()
        trazido = c.post(f"/api/videos/{video['id']}/ficha/trazer")
        depois = c.get(f"/api/videos/{video['id']}/ficha").json()

    assert [(i["tipo"], i["nome"], i["tem"]) for i in antes["itens"]] == [
        ("fotos", "texto_n3.png", False), ("fotos", "texto_n2.png", False), ("fotos", "texto_n1.png", True),
        ("audios", "narracao.wav", False),
        ("gravacoes", "fail_1.mp4", False), ("gravacoes", "fail_2.mp4", False), ("gravacoes", "fail_3.mp4", False),
        ("gravacoes", "par1_gta5.mp4", False), ("gravacoes", "par1_gta6.mp4", False)]
    assert antes["origem"] == FAILS_ID and antes["falta"] == 8
    assert next(i for i in antes["itens"] if i["nome"] == "fail_1.mp4")["descricao"] == "o melhor fail"
    assert next(i for i in gravado["itens"] if i["nome"] == "fail_1.mp4")["na_ficha"] is True
    assert trazido.status_code == 200 and trazido.json()["trazidos"] == ["gravacoes/fail_1.mp4"]
    assert next(i for i in depois["itens"] if i["nome"] == "fail_1.mp4")["tem"] is True and depois["falta"] == 7


def test_musica_a_escolher_vale_qualquer_arquivo_do_tipo(tmp_path, nicho_com_fichas):
    app, sistema, _ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_nicho(c, sistema, tmp_path, nicho_com_fichas)
        video = c.post(f"/api/canais/{canal['id']}/videos", json={"ficha": ENQUETE_ID}).json()
        sem = c.get(f"/api/videos/{video['id']}/ficha").json()
        c.put(f"/api/videos/{video['id']}/material/musicas/batida.mp3", content=b"ID3")
        com = c.get(f"/api/videos/{video['id']}/ficha").json()

    musica = lambda lista: next(i for i in lista["itens"] if i["tipo"] == "musicas")
    assert musica(sem)["qualquer"] is True and musica(sem)["tem"] is False and sem["falta"] == 1
    assert musica(com)["tem"] is True and com["falta"] == 0


def test_video_sem_ficha_nao_ganha_lista(tmp_path, nicho_com_fichas):
    """O "Com o meu material" de sempre, sem ficha: a aba Material fica como era."""
    app, sistema, _ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_nicho(c, sistema, tmp_path, nicho_com_fichas)
        video = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Minha viagem", "jeito": "material"}).json()
        lista = c.get(f"/api/videos/{video['id']}/ficha").json()
        trazer = c.post(f"/api/videos/{video['id']}/ficha/trazer")

    assert lista == {"origem": None, "itens": [], "falta": 0, "na_ficha": 0}
    assert trazer.status_code == 404


def test_canal_sem_skill_usa_a_skill_pronta_do_nicho_pela_tela(tmp_path, nicho_com_fichas):
    """09/11: o Wedson teve de copiar a pasta skill à mão (e ela foi para a Lixeira junto com o canal apagado)."""
    app, sistema, _ = montar(tmp_path)
    with cliente(app) as c:
        canal = canal_no_nicho(c, sistema, tmp_path, nicho_com_fichas)
        sem = c.get(f"/api/canais/{canal['id']}/skill")
        prontas = c.get(f"/api/canais/{canal['id']}/skills-prontas").json()
        usar = c.post(f"/api/canais/{canal['id']}/skill/usar", json={"caminho": prontas[0]["caminho"]})
        com = c.get(f"/api/canais/{canal['id']}/skill")
        de_novo = c.post(f"/api/canais/{canal['id']}/skill/usar", json={"caminho": prontas[0]["caminho"]})
        depois = c.get(f"/api/canais/{canal['id']}/skills-prontas").json()
        fora = c.post(f"/api/canais/{canal['id']}/skill/usar", json={"caminho": "../../fora/skill"})

    assert sem.status_code == 404
    assert prontas == [{"caminho": "GTA/_Para o canal/skill", "titulo": "Skill do canal de GTA"}]
    assert usar.status_code == 200, usar.text
    assert com.status_code == 200 and com.json()["versao"] == 1 and "Regras." in com.json()["texto"]
    assert (nicho_com_fichas / "GTA" / "_Para o canal" / "skill" / "SKILL.md").is_file()  # a original fica
    assert de_novo.status_code == 409
    assert depois == []  # o canal já tem skill: nada a oferecer
    assert fora.status_code == 404
