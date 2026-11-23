"""Tarefa 115a: o modo história do Atlas 2.0 (o molde do Isso Virou História). Pedido do Wedson (15/11): "evoluir o nosso
pra ficar praticamente idêntico [...] muito cuidado pra n mexer onde n precisa". O canal liga o modo; só o projeto do
Atlas 2.0 leva "historia": true. O canal sem o modo e os outros visuais seguem como estão. O Short pode ir até 100 s."""
import json
from pathlib import Path

import pytest

from servidor.etapas import Etapas, limite_do_short
from servidor.projeto_mapa import validar_e_completar
from tests.servidor.apoio import cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal

VOZ = {"perfil": "4733a968", "nome": "Voz Lupa no Mapa", "idioma": "pt"}


def projeto(tmp_path, **extra) -> Path:
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Prússia", "cenas": [
        {"id": "S01", "texto": "Por que a Prússia sumiu do mapa?", "camera": [16.0, 53.0, 1.6], "elementos": []}], **extra}),
        encoding="utf-8")
    return arquivo


def test_o_canal_liga_o_modo_historia(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        ligado = c.put(f"/api/canais/{canal['id']}/historia", json={"ligado": True})
        desligado = c.put(f"/api/canais/{canal['id']}/historia", json={"ligado": False})

    assert ligado.status_code == 200 and ligado.json()["historia"] is True
    assert desligado.json()["historia"] is False


@pytest.mark.parametrize("tema, historia, esperado", [
    ("atlas2", True, True),     # o modo vale no Atlas 2.0
    ("atlas", True, None),      # nos outros visuais, não
    ("atlas2", False, None),    # o canal sem o modo: o Atlas 2.0 de sempre
    ("atlas2", None, None),     # quem não diz (o projeto de antes) também
])
def test_so_o_atlas_2_do_canal_com_o_modo_leva_a_historia(tmp_path, tema, historia, esperado):
    arquivo = projeto(tmp_path, historia=True)  # o que o Claude escrever não vale: o modo é do painel

    p = validar_e_completar(arquivo, VOZ, "01_Prussia.mp4", tema, historia=historia)

    assert p.get("historia") is esperado


def test_o_quadro_chave_do_canal_com_o_modo_leva_a_historia_ao_projeto(tmp_path):
    """Tarefa 121: no vídeo novo do Atlas novo, a narração vem antes do quadro-chave (o 7 e o 8 trocados)."""
    from tests.servidor.apoio import ClaudeFalso, MotorFalso
    from tests.servidor.test_narracao_antes import PROJETO_DO_QUADRO, ate_o_quadro_chave
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=PROJETO_DO_QUADRO),
                     motores=MotorFalso())
    with cliente(app) as c:
        video = ate_o_quadro_chave(c, tmp_path)

    salvo = json.loads((Path(video["pasta"]) / "projeto.json").read_text(encoding="utf-8"))
    assert salvo["tema"] == "atlas2" and salvo["historia"] is True


def test_o_short_pode_ir_ate_100_segundos(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        r = c.put(f"/api/canais/{canal['id']}/duracao-do-short", json={"segundos": 100})

    assert r.status_code == 200 and r.json()["duracao_short"] == 100
    assert limite_do_short({"duracao_short": 100}) == (250, "1 minuto e 40 segundos")
    assert limite_do_short({"duracao_short": 90}) == (225, "1 minuto e meio")  # os de antes ficam como estão


def test_o_atlas_2_sempre_leva_o_modo_historia():
    """116g (15/11, "ative o modo historia no atlas ok, sem precisar marcar"): o Atlas único. O Short do Atlas 2.0 sai
    sempre no modo história, sem a caixa do canal; o vídeo longo (os takes) e os outros visuais não mudam."""
    atlas2 = Etapas._visual_do_mapa({"tema_mapa": "atlas2"})
    assert "modo história" in atlas2.lower()
    for video in ({"tema_mapa": "atlas"}, {"tema_mapa": "satelite"},
                  {"tema_mapa": "atlas2", "relacao": "take"}, {"tema_mapa": "atlas2", "formato": "longo"}):
        assert "modo história" not in Etapas._visual_do_mapa(video).lower(), video


# ----------------------------------------------------------------- 115f e 115g
def test_o_desenho_do_modo_historia_e_ilustracao_de_epoca(tmp_path):
    from servidor import figurinhas
    from tests.servidor.apoio import ComfyUIFalso
    from tests.servidor.test_figurinhas_preparo import projeto_com
    comfy = ComfyUIFalso()

    figurinhas.preparar(tmp_path, projeto_com({"tipo": "figurinha", "gerar": "a prussian grenadier"}), comfy, historia=True)

    pedido = next(c[1] for c in comfy.chamadas if c[0] == "gerar")
    assert figurinhas.ESTILO_DA_HISTORIA in pedido and "cute 3D" not in pedido
    assert "cute 3D" in figurinhas.pedido_do_desenho("a crown")  # sem o modo, o boneco 3D de sempre


def cenas(*falas):
    return [{"id": f"S{i + 1:02d}", "texto": f, "camera": [16.0, 53.0, 1.6], "elementos": []} for i, f in enumerate(falas)]


def test_o_modo_historia_poe_as_pausas_do_isso_virou_historia(tmp_path):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Prússia", "cenas": cenas(
        "Por que a Prússia sumiu do mapa?", "Começou como pedaços de terra espalhados.",
        "Então, como ela ficou tão grande?", "Soldados.", "Os reis criaram um exército enorme.",
        "Mas o exército não bastou.", "Em 1947,", "eles a aboliram por lei.")}), encoding="utf-8")

    p = validar_e_completar(arquivo, VOZ, "01_Prussia.mp4", "atlas2", historia=True)

    pausas = [c.get("pausa_depois", 0) for c in p["cenas"]]
    # o tempo total entre as falas (tarefa 116a): pergunta, pergunta, resposta curta, antes do "Mas", data
    assert pausas == [0.5, 0, 0.5, 0.5, 0.45, 0, 0.6, 0]


def test_as_pausas_da_data_e_da_pergunta_ficaram_mais_curtas():
    """18/11, o vídeo 17 do Lupa no Mapa (cinco datas e três perguntas): o Wedson ouviu \"alguns atrasinhos na voz\".
    Depois da data, 0,6 s (era 0,85); depois da pergunta, 0,5 s (era 0,6). A resposta curta e o \"Mas\" ficam."""
    from servidor import projeto_mapa
    assert (projeto_mapa.PAUSA_DEPOIS_DA_DATA, projeto_mapa.PAUSA_DEPOIS_DA_PERGUNTA) == (0.6, 0.5)
    assert (projeto_mapa.PAUSA_DEPOIS_DA_RESPOSTA, projeto_mapa.PAUSA_ANTES_DA_VIRADA) == (0.5, 0.45)


def test_o_atlas_novo_tira_o_que_entrou_e_troca_de_continente_pelo_globo():
    """18/11, o vídeo 17 do Lupa no Mapa: o Peru e os outros países ficaram pintados o vídeo inteiro, a rota amarela
    ficou 20 segundos na tela, e a câmera atravessou o mundo pelo mapa plano do Japão ao Brasil."""
    pedido = Etapas._visual_do_mapa({"tema_mapa": "atlas2"})
    assert "Só a história com lados" in pedido and "o tira (\"ate\") quando ela sai de lá" in pedido
    assert "(16) o que entra sai" in pedido and "(17) a troca de continente vai pelo globo" in pedido


def test_na_troca_de_lugar_o_desenho_do_mapa_espera_a_camera_chegar():
    """Tarefa 122, o vídeo 20 do Lupa no Mapa: com o desenho na primeira palavra da cena, a viagem virava um pulo."""
    pedido = Etapas._visual_do_mapa({"tema_mapa": "atlas2"})
    assert "(18) na cena em que a câmera troca de lugar" in pedido and "terceira ou quarta palavra" in pedido


def test_sem_o_modo_as_cenas_ficam_sem_pausa(tmp_path):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Prússia", "cenas": cenas("Por que a Prússia sumiu?", "Soldados.", "Fim.")}),
                       encoding="utf-8")

    p = validar_e_completar(arquivo, VOZ, "01_Prussia.mp4", "atlas2", historia=False)

    assert all("pausa_depois" not in c for c in p["cenas"])


def test_o_roteiro_do_modo_historia_segue_o_molde_deles():
    from servidor.etapas import ritmo_do_visual
    video = {"tema_mapa": "atlas2", "estilo": "mapa", "formato": "vertical"}

    historia = ritmo_do_visual(video)  # 116g: sem precisar do modo no canal
    assert "Isso Virou História" in historia and "\"Mas\"" in historia and "datas" in historia
    # 117c (15/11, pedido do Wedson: "a gente encaixa a história certinho, e quando terminar a história, a gente faz a
    # pergunta que encaixa com o início do vídeo [...] tem que ficar amarrado"): o gancho, o meio com a causa de cada
    # passo, os fios que fecham, a resposta nova, o fecho que amarra e a ponte só depois
    for regra in ("O gancho", "a causa vem junto", "Todo fio aberto fecha", "Um resumo do que já foi mostrado não é",
                  "O fecho (a amarração)", "Só depois, com a história terminada, vem a ponte"):
        assert regra in historia, regra
    assert ritmo_do_visual({**video, "tema_mapa": "atlas", "historia": 1}) == ""  # só no Atlas 2.0


def test_no_modo_historia_o_limite_e_o_tempo_e_nao_as_palavras():
    """117b (15/11): o limite de 235 palavras (os 100 s menos 6 s de pausas) virou o tempo medido
    (tests/servidor/test_tempo_de_fala.py); fora do Atlas novo, o limite continua em palavras."""
    from servidor.etapas import limite_da_fala
    video = {"duracao_short": 100, "tema_mapa": "atlas2", "estilo": "mapa"}

    assert "medido em tempo" in limite_da_fala(video) and "palavras de fala" not in limite_da_fala(video)
    assert limite_do_short({**video, "tema_mapa": "satelite"}) == (250, "1 minuto e 40 segundos")
    assert limite_da_fala({**video, "tema_mapa": "satelite"}) == ("no máximo 1 minuto e 40 segundos, ou seja, até 250 "
                                                                  "palavras de fala (o limite é do canal)")


def test_o_limite_e_o_teto_e_a_historia_acaba_quando_fica_melhor():
    """22/11, pedido do Wedson: "a história pode acabar se ele decidir que fica melhor assim, claro com regras pra ele não
    fazer besteira [...] o tempo limite é aquele mas não é obrigado a usar tudo". Nos Shorts do Lupa, os dois mais vistos
    têm 75 s e os de 100 s ou mais, os menos vistos; o pedido mandava usar quase todo o tempo."""
    from servidor.etapas import RITMO_DA_HISTORIA, limite_da_fala
    pedido = limite_da_fala({"duracao_short": 100, "tema_mapa": "atlas2", "estilo": "mapa"})

    assert "quase todo o tempo" not in pedido and "quase todo o tempo" not in RITMO_DA_HISTORIA
    assert "não precisa usar todo o tempo" in pedido and "60 segundos" in pedido  # o teto, com um piso para não sair raso
    assert "o gancho, a virada" in pedido  # o que nunca sai para encurtar


def test_o_painel_confere_a_linha_do_tempo_e_o_documento(tmp_path):
    from servidor.projeto_mapa import ProjetoInvalido
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Prússia", "cenas": [
        {"id": "S01", "texto": "Em 1740, o rei soldado.", "camera": [16.0, 53.0, 1.6], "elementos": [
            {"tipo": "ano", "nome": "O rei soldado"}, {"tipo": "documento", "cabecalho": "Conselho"}]}]}), encoding="utf-8")

    with pytest.raises(ProjetoInvalido) as erro:
        validar_e_completar(arquivo, VOZ, "01_Prussia.mp4", "atlas2", historia=True)

    assert "precisa de \"ano\"" in str(erro.value) and "precisa de \"titulo\"" in str(erro.value)


# ----------------------------------------------------------------- 115h: o SEO no molde do Isso Virou História
def test_o_pacote_do_modo_historia_segue_o_seo_deles():
    from servidor import ficha_de_seo
    from tests.servidor.apoio import FICHA_DE_TESTE
    ficha = ficha_de_seo.Ficha.model_validate(FICHA_DE_TESTE)
    pacote = {"titulo": "Por que a Prússia sumiu do mapa? #Shorts", "tags": [], "pilar": "Batalhas",
              "descricao": "Ela tinha o maior exército da Europa para o tamanho dela. E um dia, por lei, deixou de existir.\n\n"
                           "Frederico I: Antoine Pesne, domínio público, commons.wikimedia.org\n"
                           "#shorts #prussia #historia #mapas"}

    assert ficha_de_seo.problemas(pacote, ficha, True, historia=True) == []
    fora = ficha_de_seo.problemas(pacote, ficha, True)  # sem o modo, a ficha de sempre
    assert any("frase do canal" in p for p in fora) and any("tags" in p for p in fora)
    outra = {**pacote, "titulo": "Por que a Prússia sumiu do mapa? #prussia"}
    assert any("#Shorts" in p for p in ficha_de_seo.problemas(outra, ficha, True, historia=True))
    poucas = {**pacote, "descricao": pacote["descricao"].replace(" #mapas", "").replace(" #historia", "")}
    assert any("hashtags" in p for p in ficha_de_seo.problemas(poucas, ficha, True, historia=True))


def test_o_lembrete_do_titulo_acompanha_o_shorts_no_titulo(tmp_path):
    from servidor import pacote as pac
    p = pac.Pacote.model_validate({"titulo": "Por que a Prússia sumiu do mapa? #Shorts", "descricao": "x", "tags": []})

    lembretes = pac.lembretes(tmp_path / "canal" / "videos" / "01", p)

    assert any("#Shorts" in l for l in lembretes)
    assert not any("Hashtag não vai no título" in l for l in lembretes)


def test_a_aproximacao_lenta_vale_do_proximo_quadro_chave_em_diante(tmp_path):
    """15/11, depois da comparação: "pode dar push, aplico no próximo vídeo". O painel põe a aproximação no projeto do
    modo história quando faz o quadro-chave; o vídeo que já tem o projeto pronto monta como estava (o motor, sozinho,
    deixa a câmera parada). O que o Claude escrever não vale: a aproximação é do painel."""
    from servidor.projeto_mapa import APROXIMACAO_DA_HISTORIA
    arquivo = projeto(tmp_path, aproximacao=0.5)

    com = validar_e_completar(arquivo, VOZ, "01_Prussia.mp4", "atlas2", historia=True)
    assert com["aproximacao"] == APROXIMACAO_DA_HISTORIA == 0.012
    sem = validar_e_completar(projeto(tmp_path, aproximacao=0.5), VOZ, "01_Prussia.mp4", "atlas2", historia=False)
    assert "aproximacao" not in sem


def test_o_desenho_guardado_com_outro_estilo_e_refeito(tmp_path):
    """15/11: o painel guarda cada desenho pelo pedido. Os do vídeo 04 (e os do Chile, se o quadro-chave antigo chegar a
    desenhar) saíram com o estilo de antes do ajuste, com gente sobrando. Com o estilo anotado no registro, o desenho de
    outro estilo é refeito, em vez de reaproveitado. Fora do modo, o desenho de sempre (o registro antigo, sem o estilo
    anotado, é o 3D de sempre) continua valendo."""
    from servidor import figurinhas
    from tests.servidor.apoio import ComfyUIFalso
    from tests.servidor.test_figurinhas_preparo import projeto_com
    comfy = ComfyUIFalso()
    projeto = projeto_com({"tipo": "figurinha", "gerar": "a blazing tropical sun"})

    def desenhos():
        return sum(c[0] == "gerar" for c in comfy.chamadas)

    figurinhas.preparar(tmp_path, projeto, comfy)
    figurinhas.preparar(tmp_path, projeto, comfy)
    assert desenhos() == 1  # sem o modo: reaproveita
    registro = figurinhas.ler_registro(tmp_path)
    for item in registro.values():
        item.pop("estilo", None)  # como o registro de antes deste ajuste
    (tmp_path / figurinhas.PASTA / figurinhas.REGISTRO).write_text(json.dumps(registro), encoding="utf-8")
    figurinhas.preparar(tmp_path, projeto, comfy)
    assert desenhos() == 1  # o registro antigo conta como o 3D de sempre
    figurinhas.preparar(tmp_path, projeto, comfy, historia=True)
    assert desenhos() == 2  # no modo: outro estilo, refaz
    figurinhas.preparar(tmp_path, projeto, comfy, historia=True)
    assert desenhos() == 2  # e depois reaproveita o de época


# ----------------------------------------------------------------- 116a: a duração que a conferência espera
def test_a_conferencia_conta_a_duracao_como_o_atlas_novo_monta(tmp_path):
    """A conferência do vídeo final compara a duração do MP4 com a da narração. No Atlas novo, o buraco entre as falas
    é contado da última palavra de uma cena à primeira da seguinte; a conta do painel é a mesma do motor."""
    import struct
    import wave
    from servidor import conferencia

    (tmp_path / "audio").mkdir()
    cenas = []
    for i, (dur, ini, fim) in enumerate([(2.0, 0.1, 1.9), (3.0, 0.15, 2.8), (1.5, 0.1, 1.4)]):
        cid = f"S{i + 1:02d}"
        with wave.open(str(tmp_path / "audio" / f"{cid}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
            w.writeframes(struct.pack("<h", 0) * int(16000 * dur))
        (tmp_path / "audio" / f"{cid}.json").write_text(json.dumps(
            {"words": [{"word": "um", "start": ini, "end": ini + 0.3}, {"word": "dois", "start": fim - 0.3, "end": fim}]}),
            encoding="utf-8")
        cenas.append({"id": cid, "texto": "um dois"})
    cenas[0]["pausa_depois"] = 0.85
    cenas[1]["texto"] = "um dois."  # 117a: depois do ponto, 0,35 s
    projeto = {"tema": "atlas2", "historia": True, "laco": True, "respiro_inicial": 0.0, "cenas": cenas}

    # S01 fala até 1,9; S02 começa a falar 0,85 depois (2,75) e vai até 2,75 + 2,65 = 5,4; S03 começa 0,35 depois
    # (5,75) e fala até 5,75 + 1,3 = 7,05; no laço, o vídeo acaba 0,35 s depois da última palavra
    assert conferencia.duracao_da_narracao(tmp_path, projeto) == pytest.approx(7.05 + 0.35, abs=0.01)


# ----------------------------------------------------------------- 116i: no Atlas, desenho de época, não ícone
def projeto_com_icone(tmp_path, icone):
    arquivo = tmp_path / f"projeto_{icone}.json"
    arquivo.write_text(json.dumps({"titulo": "Chile", "cenas": [
        {"id": "S01", "texto": "Mas os mapuches resistiram.", "camera": [-72.0, -37.0, 2.0], "elementos": [
            {"tipo": "icone", "icone": icone, "pos": [-72.6, -36.4], "tam": 90, "em": ":resistiram"}]}]}), encoding="utf-8")
    return arquivo


def test_no_atlas_o_icone_de_silhueta_volta_para_virar_desenho_de_epoca(tmp_path):
    """15/11, o Chile no Atlas novo: as espadas ("crossed-swords") e o navio ("sailboat") entraram como ícone e saíram
    como uma mancha branca (a silhueta branca com o contorno branco). O pedido do Atlas ainda mandava usar o ícone de
    barco, e nada barrava. No Atlas, o que aparece é desenho de época; só o X vermelho e a seta continuam ícone."""
    from servidor.projeto_mapa import ProjetoInvalido

    for icone in ("crossed-swords", "sailboat"):
        with pytest.raises(ProjetoInvalido) as erro:
            validar_e_completar(projeto_com_icone(tmp_path, icone), VOZ, "06_Chile.mp4", "atlas2", historia=True)
        assert "desenho de época" in str(erro.value) and "figurinha" in str(erro.value), icone
    assert validar_e_completar(projeto_com_icone(tmp_path, "cross-mark"), VOZ, "06_Chile.mp4", "atlas2", historia=True)
    # fora do Atlas novo (o vídeo longo, os outros visuais), o ícone continua valendo
    assert validar_e_completar(projeto_com_icone(tmp_path, "crossed-swords"), VOZ, "06_Chile.mp4", "atlas2", historia=False)


def test_o_pedido_do_atlas_troca_o_icone_pelo_desenho_de_epoca():
    atlas2 = Etapas._visual_do_mapa({"tema_mapa": "atlas2"})
    regra = atlas2[atlas2.index("modo história"):]

    assert "nada de ícone" in regra and "\"cross-mark\"" in regra and "navio" in regra and "\"gerar\"" in regra


def test_a_figurinha_que_anda_precisa_de_em_e_para(tmp_path):
    """116i: o navio de época anda com "mover" (como o ícone); o "mover" sem "em" ou sem "para" volta para a IA."""
    from servidor.projeto_mapa import ProjetoInvalido

    def com(mover):
        arquivo = tmp_path / "navio.json"
        arquivo.write_text(json.dumps({"titulo": "Chile", "cenas": [
            {"id": "S01", "texto": "Em 1843, o Chile ocupou o Estreito.", "camera": [-72.0, -45.0, 2.0], "elementos": [
                {"tipo": "figurinha", "gerar": "an 18th-century Spanish galleon with full sails, side view",
                 "pos": [-76.3, -43.5], "em": ":1843", "mover": mover}]}]}), encoding="utf-8")
        return arquivo

    assert validar_e_completar(com({"em": ":ocupou", "para": [-75.6, -52.5], "dur": 1.6}), VOZ, "06.mp4", "atlas2",
                               historia=True)
    with pytest.raises(ProjetoInvalido, match="mover"):
        validar_e_completar(com({"para": [-75.6, -52.5]}), VOZ, "06.mp4", "atlas2", historia=True)


# ----------------------------------------------------------------- 116j: os restos do Atlas antigo
ATLAS_NOVO = {"tema_mapa": "atlas2", "estilo": "mapa", "formato": "vertical"}
ATLAS_LONGO = {"tema_mapa": "atlas2", "estilo": "mapa", "formato": "longo"}  # o longo continua como estava


def test_no_atlas_novo_o_pedido_sai_sem_as_frases_do_atlas_antigo():
    """15/11, pedido do Wedson: "procure mais vestígios aí dos vídeos mais antigos [...] A nova versão deve passar lisa".
    O pedido do Atlas ainda mandava o bonequinho com emoção, o balão, a piada, o navio de ícone e "nada de gravura", e o
    bloco do modo história só dizia que "vale por cima" (foi assim que o navio de ícone passou no Chile)."""
    novo = Etapas._visual_do_mapa(ATLAS_NOVO)
    base = novo[:novo.index(" Este canal usa o modo história")]

    for resto in ("bonequinho", "emocao", "balão", "piada", "pimenta", "com olhos", "ícone de barco", "nada de gravura",
                  "\"etiqueta\"", "bandeira dentro das letras", "frase-guia", "lado a lado"):
        assert resto not in base, resto
    assert "\"contador\"" in base and "\"retrato\"" in base and "\"mover\"" in base and "desenho de época" in base


def test_cada_frase_antiga_esta_uma_vez_no_pedido_dos_outros_visuais():
    """Se o pedido do Atlas mudar, a troca do Atlas novo não pode se perder calada."""
    from servidor.etapas import FORA_DO_MOLDE

    antigo = Etapas._visual_do_mapa(ATLAS_LONGO)
    for frase, _troca in FORA_DO_MOLDE:
        assert antigo.count(frase) == 1, frase[:60]


def projeto_com_elemento(tmp_path, elemento):
    arquivo = tmp_path / "resto.json"
    arquivo.write_text(json.dumps({"titulo": "Chile", "cenas": [
        {"id": "S01", "texto": "Mas os mapuches resistiram.", "camera": [-72.0, -37.0, 2.0],
         "elementos": [{"pos": {"x": 540, "y": 900}, "em": ":resistiram", **elemento}]}]}), encoding="utf-8")
    return arquivo


@pytest.mark.parametrize("elemento, motivo", [
    ({"tipo": "figurinha", "gerar": "a mapuche warrior", "emocao": "raiva"}, "emocao"),
    ({"tipo": "figurinha", "gerar": "a mapuche warrior", "fala": "Daqui não passam!"}, "balão"),
    ({"tipo": "figurinha", "gerar": "a cartoon red chili pepper, 3D render"}, "desenho de época"),
    ({"tipo": "figurinha", "gerar": "a cute Chile flag character with eyes"}, "desenho de época"),
])
def test_no_atlas_novo_o_painel_recusa_o_resto_do_atlas_antigo(tmp_path, elemento, motivo):
    from servidor.projeto_mapa import ProjetoInvalido

    with pytest.raises(ProjetoInvalido, match=motivo):
        validar_e_completar(projeto_com_elemento(tmp_path, elemento), VOZ, "06.mp4", "atlas2", historia=True,
                            figurinhas=lambda pasta, projeto: [])
    assert validar_e_completar(projeto_com_elemento(tmp_path, elemento), VOZ, "06.mp4", "atlas2", historia=False,
                               figurinhas=lambda pasta, projeto: [])  # fora do Atlas novo, como antes


def test_o_ajuste_do_atlas_novo_leva_as_regras_do_molde():
    """116j: o pedido da etapa Ajustes não levava as regras do modo; o ícone que o Claude pusesse no ajuste era recusado e
    derrubava a etapa, sem a chance de corrigir."""
    from servidor.etapas import regras_do_molde_no_ajuste

    assert "nada de ícone para objeto" in regras_do_molde_no_ajuste({"historia": True})
    assert regras_do_molde_no_ajuste({"tema": "atlas2"}) == ""


def test_a_skill_antiga_do_canal_nao_traz_o_visual_antigo():
    """116j: as skills do Lupa (v4, do GeoGlobeTales: a piada da pimenta) e do Roma (v5, do pergaminho: o medalhão e os
    ícones do game-icons.net) entram no pedido; no Atlas novo, vale o molde."""
    from servidor.etapas import HISTORIA_DO_ATLAS2

    assert "skill do canal" in HISTORIA_DO_ATLAS2 and "medalhão" in HISTORIA_DO_ATLAS2


# ----------------------------------------------------------------- 118: o que o vídeo 10 (Rio Amazonas) mostrou
@pytest.mark.parametrize("tipo", ["esquema", "corte", "lupa", "cartao", "grafico", "barras"])
def test_no_atlas_o_quadro_de_cartao_do_atlas_antigo_volta(tmp_path, tipo):
    """16/11, o vídeo 10: "A cheia em Manaus", "A largura do rio" e "A margem do rio" eram os quadros de cartão do Atlas
    antigo ("ele está fazendo um quadradinho com as ilustrações [...] estranha"); no Atlas, a explicação acontece no mapa
    e nos desenhos de época."""
    from servidor.projeto_mapa import ProjetoInvalido

    with pytest.raises(ProjetoInvalido, match="desenho de época"):
        validar_e_completar(projeto_com_elemento(tmp_path, {"tipo": tipo, "titulo": "A MARGEM DO RIO"}), VOZ, "10.mp4",
                            "atlas2", historia=True, figurinhas=lambda pasta, projeto: [])


def test_o_pedido_do_atlas_diz_que_o_que_a_fala_nega_nao_aparece():
    """16/11, o vídeo 10: na fala "quase não há gente", o desenho mostrava uma casa."""
    from servidor.etapas import HISTORIA_DO_ATLAS2

    assert "o que ela nega não aparece" in HISTORIA_DO_ATLAS2 and "riscar" in HISTORIA_DO_ATLAS2
    novo = Etapas._visual_do_mapa(ATLAS_NOVO)
    base = novo[:novo.index(" Este canal usa o modo história")]
    assert "\"lupa\"" not in base or "não entram" in base
    assert "o X sai sempre vermelho" in HISTORIA_DO_ATLAS2
