"""Tarefa 47: o pacote com SEO profissional e a capa. Pedido do Wedson em 10/11: "arrumar o SEO do vídeo para ficar bem
profissional, as palavras-chave, tudo certinho", "o nome [do canal] entra no SEO também", "o título e a foto são a
embalagem, têm que ser chamativos; pense nisso como publicidade" e "criar uma capinha mais chamativa".

Antes do Claude, o painel pesquisa o que as pessoas digitam no YouTube sobre o assunto (o autocompletar, no Brasil) e
guarda em seo.json; o pedido do pacote leva a pesquisa. Depois, o motor desenha o quadro mais forte sem legenda e o
painel escreve o texto da capa por cima: capa.jpg, na pasta do vídeo."""
import json
from pathlib import Path

from PIL import Image, ImageChops

from servidor import seo
from tests.servidor.apoio import ClaudeFalso, ConferenteFalso, MotorFalso, SugestoesFalsas, cliente, montar
from tests.servidor.test_fila_e_roteiro import esperar
from tests.servidor.test_pacote import ate_o_pacote


def painel(tmp_path, cenario="pacote_seo", sugestoes=None):
    claude, motor = ClaudeFalso(cenarios=["escreve", "projeto", cenario]), MotorFalso()
    sugestoes = sugestoes or SugestoesFalsas()
    app, *_ = montar(tmp_path, claude=claude, motores=motor, conferente=ConferenteFalso(), sugestoes=sugestoes)
    return app, claude, motor, sugestoes


def test_as_sementes_da_pesquisa_saem_do_titulo():
    assert seo.sementes("Por que Roma destruiu a própria obra-prima?") == ["roma destruiu", "roma"]
    assert seo.sementes("O exército de César ergueu um morro de 8 andares em 25 dias") == ["exército césar", "césar"]
    assert seo.sementes("Por que GTA 6 demorou tanto?") == ["gta 6", "gta"]
    assert seo.sementes("Piratas") == ["piratas"]


def test_o_pacote_pesquisa_as_palavras_chave_antes_do_claude(tmp_path):
    app, claude, _motor, sugestoes = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")

    pedido = claude.chamadas[2].texto
    assert sugestoes.chamadas == ["piratas", "roma", "historia"]  # o assunto e o nicho (tarefa 57)
    assert "piratas curiosidades" in pedido and "Roma em Mapas" in pedido  # o que se busca e o nome do canal
    assert "embalagem" in pedido and "capa" in pedido
    pesquisa = json.loads((Path(video["pasta"]) / "seo.json").read_text(encoding="utf-8"))
    assert pesquisa["sugestoes"]["piratas"][0] == "piratas curiosidades"


def test_o_pacote_traz_tres_capas_os_titulos_e_o_comentario_fixado(tmp_path):
    """Tarefa 50 (pedido do Wedson em 10/11: "gere três capas alternativas para eu escolher"): cada alternativa com o seu
    gancho e a sua cena; a primeira já vira o capa.jpg."""
    app, _claude, motor, _ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")
        pacote = c.get(f"/api/videos/{video['id']}/pacote").json()
        imagem = c.get(pacote["capas"][1]["url"])

    pasta = Path(video["pasta"])
    assert [a for m, _p, a in motor.chamadas if m == "mapa" and "--capa" in a] == [
        ["--capa", "S02"], ["--capa", "S01"], ["--capa", "S02"]]  # o quadro da cena de cada uma, sem legenda
    assert [(c["numero"], c["texto"], c["escolhida"]) for c in pacote["capas"]] == [
        (1, "ROMA CONTRA OS PIRATAS", True), (2, "3 MESES?", False), (3, "O FIM DOS PIRATAS", False)]
    assert len(pacote["titulos_alternativos"]) == 2 and pacote["palavras_chave"]
    assert "Comenta" in pacote["comentario_fixado"]
    assert imagem.status_code == 200 and imagem.headers["content-type"] == "image/jpeg"
    assert "no-store" in imagem.headers["cache-control"]  # a capa refeita tem o mesmo nome
    assert (pasta / "capa.jpg").read_bytes() == (pasta / "capa-1.jpg").read_bytes()
    capa = Image.open(pasta / "capa-1.jpg")
    assert capa.size == (1080, 1920)
    base = Image.open(pasta / "capa-base-1.png").convert("RGB")
    alto, baixo = (0, 0, 1080, 760), (0, 1500, 1080, 1920)
    assert ImageChops.difference(capa.convert("RGB").crop(alto), base.crop(alto)).getbbox() is not None  # o texto no alto
    assert ImageChops.difference(capa.convert("RGB").crop(baixo), base.crop(baixo)).convert("L").point(
        lambda v: 255 if v > 60 else 0).getbbox() is None  # embaixo, a imagem como estava


def test_escolher_outra_capa_troca_o_capa_jpg(tmp_path):
    app, *_ = painel(tmp_path)
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")
        r = c.post(f"/api/videos/{video['id']}/capas/2/escolher")
        pacote = c.get(f"/api/videos/{video['id']}/pacote").json()
        nao_existe = c.post(f"/api/videos/{video['id']}/capas/7/escolher")

    pasta = Path(video["pasta"])
    assert r.status_code == 200 and nao_existe.status_code == 404
    assert (pasta / "capa.jpg").read_bytes() == (pasta / "capa-2.jpg").read_bytes()
    assert [c["escolhida"] for c in pacote["capas"]] == [False, True, False]


def test_o_pacote_com_uma_capa_so_continua_valendo(tmp_path):
    app, _claude, motor, _ = painel(tmp_path, cenario="pacote_uma_capa")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")
        pacote = c.get(f"/api/videos/{video['id']}/pacote").json()

    assert [c["texto"] for c in pacote["capas"]] == ["ROMA CONTRA OS PIRATAS"] and pacote["capa"]


def test_sem_internet_o_pacote_sai_assim_mesmo(tmp_path):
    app, _claude, _motor, _ = painel(tmp_path, sugestoes=SugestoesFalsas(falha=True))
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")

    pesquisa = json.loads((Path(video["pasta"]) / "seo.json").read_text(encoding="utf-8"))
    assert pesquisa["sugestoes"] == {} and pesquisa["avisos"]


def test_pacote_sem_capa_continua_como_antes(tmp_path):
    """O pacote de antes (sem capa nem alternativas) abre igual; o painel não monta capa sem o texto dela."""
    app, _claude, motor, _ = painel(tmp_path, cenario="pacote")
    with cliente(app) as c:
        video = ate_o_pacote(c, tmp_path)
        esperar(c, video, 11, "concluida")
        pacote = c.get(f"/api/videos/{video['id']}/pacote").json()

    assert pacote["titulo"] == "Como Roma acabou com os piratas em 3 meses?"
    assert pacote["capa"] is None and pacote["capas"] == [] and pacote["titulos_alternativos"] == []
    assert not any("--capa" in a for _m, _p, a in motor.chamadas)
