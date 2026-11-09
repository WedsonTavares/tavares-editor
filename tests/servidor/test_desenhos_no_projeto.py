"""Tarefa 34: a validação do projeto do mapa conhece os desenhos novos (área, linha, lupa e corte) e barra, antes do render,
o que derrubaria o motor."""
import json

import pytest

from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar

VOZ = {"perfil": "7de80535", "nome": "IA", "idioma": "pt"}
FUCINO = [13.55, 41.98]
LAGO = {"tipo": "area", "elipse": {"centro": FUCINO, "raios_km": [9, 6]},
        "eventos": [{"tipo": "encolher", "em": ":encolhe", "para": 0.4}]}
TUNEL = {"tipo": "linha", "pontos": [[13.44, 41.98], [13.36, 41.99]], "em": ":tunel", "tracejada": True}
CORTE = {"tipo": "corte", "relevo": [0.3, 0.6, 0.9, 0.4, 0.2],
         "agua": [{"de": 0, "ate": 0.3, "nivel": 0.5, "baixar": {"em": ":encolhe", "para": 0.35}}],
         "tunel": {"de": [0.3, 0.4], "para": [0.85, 0.2], "em": ":tunel"},
         "rotulos": [{"x": 0.1, "y": 0.7, "texto": "LAGO"}]}


def validar(tmp_path, *elementos):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Fucino", "cenas": [
        {"id": "S01", "texto": "O túnel seca o lago, que encolhe.", "camera": [13.3, 42.0, 3.0], "elementos": list(elementos)}]},
        ensure_ascii=False), encoding="utf-8")
    return validar_e_completar(arquivo, VOZ, "01_Fucino.mp4")


def test_lago_tunel_lupa_e_corte_passam(tmp_path):
    lupa = {"tipo": "lupa", "centro": FUCINO, "km": 50, "pos": {"x": 540, "y": 900}, "titulo": "LAGO FUCINO",
            "elementos": [LAGO, TUNEL, {"tipo": "icone", "icone": "cave-entrance", "pos": [13.44, 41.98]},
                          {"tipo": "rotulo", "texto": "VALE", "pos": [13.3, 41.99]}]}

    projeto = validar(tmp_path, lupa, CORTE, LAGO, TUNEL)

    assert [e["tipo"] for e in projeto["cenas"][0]["elementos"]] == ["lupa", "corte", "area", "linha"]


def png_de_icone() -> bytes:
    """Como o game-icons.net entrega: o desenho branco num fundo preto de 512 px."""
    import io
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (512, 512), (0, 0, 0))
    ImageDraw.Draw(im).ellipse((100, 150, 400, 360), fill=(255, 255, 255))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def internet(monkeypatch):
    """O game-icons.net de mentira: tem o dig-hole e o shovel-like; o resto é 404."""
    import urllib.error
    from servidor import icones_da_internet
    pedidos = []

    def baixar(url):
        pedidos.append(url)
        if url.endswith(("/delapouite/dig-hole.png", "/lorc/spade.png")):
            return png_de_icone()
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    monkeypatch.setattr(icones_da_internet, "baixar", baixar)
    return pedidos


def test_icone_que_falta_vem_da_internet_para_a_pasta_do_video(tmp_path, internet):
    """Pedido do Wedson (09/11): se a IA sentir falta de um recurso, ela pode pegar na internet. O ícone do game-icons.net
    ("autor/nome") é baixado uma vez, convertido como os do motor e guardado em icones/ da pasta do vídeo."""
    from PIL import Image
    lupa = {"tipo": "lupa", "centro": FUCINO, "km": 40, "elementos": [{"tipo": "icone", "icone": "lorc/spade", "pos": FUCINO}]}
    cartao = {"tipo": "cartao", "linhas": [{"icone": "delapouite/dig-hole", "numero": 40, "rotulo": "POÇOS"}]}

    validar(tmp_path, cartao, lupa)
    validar(tmp_path, cartao, lupa)

    assert sorted(internet) == ["https://game-icons.net/icons/ffffff/000000/1x1/delapouite/dig-hole.png",
                                "https://game-icons.net/icons/ffffff/000000/1x1/lorc/spade.png"]  # uma vez só
    icone = Image.open(tmp_path / "icones" / "delapouite--dig-hole.png")
    assert icone.mode == "L" and icone.getbbox() == (0, 0) + icone.size  # recortado no desenho, como os do motor


def test_icone_que_nao_existe_nem_na_internet_e_barrado(tmp_path, internet):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, {"tipo": "icone", "icone": "lorc/nao-existe", "pos": FUCINO})

    assert "lorc/nao-existe" in str(e.value) and "game-icons.net" in str(e.value)


@pytest.mark.parametrize("nome", ["../segredo", "https://exemplo.com/x", "lorc/../../x", "Lorc/Spade"])
def test_nome_estranho_nao_vai_para_a_internet(tmp_path, internet, nome):
    with pytest.raises(ProjetoInvalido):
        validar(tmp_path, {"tipo": "icone", "icone": nome, "pos": FUCINO})

    assert internet == []


def validar_cenas(tmp_path, cenas):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Globo", "cenas": cenas}, ensure_ascii=False), encoding="utf-8")
    return validar_e_completar(arquivo, VOZ, "01_Globo.mp4")


def cena(n, **extra):
    return {"id": f"S{n:02d}", "texto": "Uma frase da cena.", "camera": [12.5, 41.9, 2.4], **extra}


def test_globo_na_abertura_e_numa_viagem_passa(tmp_path):
    """Tarefa 38: o globo da abertura e o do meio do vídeo, com cuidado e sem exagero (pedido do Wedson, 09/11)."""
    projeto = validar_cenas(tmp_path, [cena(1, globo={"de": [-40, 10]}), cena(2), cena(3, globo={}), cena(4, globo=True)])

    assert projeto["cenas"][0]["globo"] == {"de": [-40, 10]}


@pytest.mark.parametrize("cenas, trecho", [
    ([cena(1), {"id": "S02", "texto": "Sem câmera.", "globo": {}}], "camera"),
    ([cena(1, globo={"de": [-200, 10]})], "de"),
    ([cena(1, globo={"dur": 20})], "dur"),
    ([cena(1, globo="sim")], "globo"),
    ([cena(n, globo={}) for n in range(1, 5)], "no máximo 3"),
])
def test_globo_que_exagera_ou_quebraria_o_motor_e_barrado(tmp_path, cenas, trecho):
    with pytest.raises(ProjetoInvalido) as e:
        validar_cenas(tmp_path, cenas)

    assert trecho in str(e.value)


@pytest.mark.parametrize("elemento, trecho", [
    ({"tipo": "area"}, "pontos ou elipse"),
    ({"tipo": "area", "pontos": [[13.5, 42.0], [13.6, 42.0]]}, "pontos ou elipse"),
    ({"tipo": "area", "elipse": {"centro": FUCINO, "raios_km": [0, 6]}}, "raios_km"),
    ({"tipo": "area", "elipse": {"centro": FUCINO}, "estilo": "neon"}, "estilo"),
    ({**LAGO, "eventos": [{"tipo": "explodir", "em": ":lago"}]}, "evento"),
    ({**LAGO, "eventos": [{"tipo": "encolher"}]}, "evento"),
    ({"tipo": "linha", "pontos": [[13.4, 41.9]]}, "pontos"),
    ({"tipo": "lupa", "centro": FUCINO, "elementos": []}, "km"),
    ({"tipo": "lupa", "centro": FUCINO, "km": 40, "elementos": [{"tipo": "cartao", "linhas": []}]}, "dentro da lupa"),
    ({"tipo": "lupa", "centro": FUCINO, "km": 40, "elementos": [{"tipo": "icone", "icone": "nao-existe", "pos": FUCINO}]},
     "não existe"),
    ({"tipo": "corte", "relevo": [0.3]}, "relevo"),
    ({"tipo": "corte", "relevo": [0.3, 1.4]}, "relevo"),
    ({**CORTE, "tunel": {"de": [0.3, 0.4]}}, "tunel"),
    ({**CORTE, "agua": [{"de": 0, "ate": 0.3, "nivel": 2}]}, "agua"),
])
def test_desenho_que_derrubaria_o_motor_e_barrado(tmp_path, elemento, trecho):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, elemento)

    assert trecho in str(e.value)
