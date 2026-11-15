"""Tarefa 115a: o modo história do Atlas 2.0 (o molde do Isso Virou História). Pedido do Wedson (15/11): "evoluir o nosso
pra ficar praticamente idêntico [...] muito cuidado pra n mexer onde n precisa". O canal liga o modo; só o projeto do
Atlas 2.0 leva "historia": true. O canal sem o modo e os outros visuais seguem como estão. O Short pode ir até 100 s."""
import json
from pathlib import Path

import pytest

from servidor.etapas import Etapas, limite_do_short
from servidor.projeto_mapa import validar_e_completar
from tests.servidor.apoio import cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro
from tests.servidor.test_quadro_chave import painel_do_mapa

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
    app, *_ = painel_do_mapa(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas2"})
        c.put(f"/api/canais/{canal['id']}/historia", json={"ligado": True})
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, video, 7, "esperando_aprovacao", limite=15)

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


def test_o_pedido_do_atlas_2_so_muda_com_o_modo():
    sem = Etapas._visual_do_mapa({"tema_mapa": "atlas2"})
    com = Etapas._visual_do_mapa({"tema_mapa": "atlas2", "historia": 1})

    assert com.startswith(sem) and "modo história" in com.lower()
    assert "modo história" not in sem.lower()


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
    assert pausas == [0.6, 0, 0.6, 0.45, 0.4, 0, 0.8, 0]  # pergunta, pergunta, resposta curta, antes do "Mas", data


def test_sem_o_modo_as_cenas_ficam_sem_pausa(tmp_path):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Prússia", "cenas": cenas("Por que a Prússia sumiu?", "Soldados.", "Fim.")}),
                       encoding="utf-8")

    p = validar_e_completar(arquivo, VOZ, "01_Prussia.mp4", "atlas2", historia=False)

    assert all("pausa_depois" not in c for c in p["cenas"])


def test_o_roteiro_do_modo_historia_segue_o_molde_deles():
    from servidor.etapas import RITMO_DO_ATLAS2, ritmo_do_visual
    video = {"tema_mapa": "atlas2", "estilo": "mapa", "formato": "vertical"}

    assert ritmo_do_visual(video) == RITMO_DO_ATLAS2  # sem o modo, o de sempre
    historia = ritmo_do_visual({**video, "historia": 1})
    assert "Isso Virou História" in historia and "\"Mas\"" in historia and "datas" in historia
    assert ritmo_do_visual({**video, "tema_mapa": "atlas", "historia": 1}) == ""  # só no Atlas 2.0


def test_no_modo_historia_a_fala_deixa_lugar_para_as_pausas():
    video = {"duracao_short": 100, "tema_mapa": "atlas2", "estilo": "mapa"}

    assert limite_do_short(video) == (250, "1 minuto e 40 segundos")
    assert limite_do_short({**video, "historia": 1}) == (235, "1 minuto e 40 segundos")  # 6 s de pausas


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
