"""Tarefa 48: a validação do projeto do mapa conhece a luz, o ambiente, a foto e o impacto. A foto vem do Wikimedia
Commons (só domínio público, CC0, CC BY e CC BY-SA, como no documentário), baixada uma vez para fotos/ da pasta do vídeo,
com o crédito em fotos/creditos.json (vai para a descrição no pacote)."""
import io
import json

import pytest
from PIL import Image

from servidor import fotos_da_internet
from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar

VOZ = {"perfil": "7de80535", "nome": "IA", "idioma": "pt"}


def validar(tmp_path, elementos=(), **cena):
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Piratas", "cenas": [
        {"id": "S01", "texto": "Pompeu limpou o mar em três meses.", "camera": [16.0, 37.8, 1.6],
         "elementos": list(elementos), **cena}]}, ensure_ascii=False), encoding="utf-8")
    return validar_e_completar(arquivo, VOZ, "01_Piratas.mp4")


def jpg() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (1280, 900), (120, 90, 60)).save(buf, format="JPEG")
    return buf.getvalue()


COMMONS = {
    "Pompey the Great.jpg": {"licenca": "Public domain", "autor": "<a href='x'>Desconhecido</a>"},
    "Galera romana.jpg": {"licenca": "CC BY-SA 4.0", "autor": "Fulano"},
    "Foto proibida.jpg": {"licenca": "CC BY-NC 2.0", "autor": "Beltrano"},
}


@pytest.fixture
def commons(monkeypatch):
    """O Wikimedia Commons de mentira: três arquivos, um com licença que não serve (NC)."""
    consultas, baixados = [], []

    def consultar(titulo):
        consultas.append(titulo)
        dados = COMMONS.get(titulo)
        if dados is None:
            return None
        return {"url": f"https://upload.wikimedia.org/{titulo}", "licenca": dados["licenca"], "autor": dados["autor"],
                "pagina": f"https://commons.wikimedia.org/wiki/File:{titulo}"}

    def baixar(url):
        baixados.append(url)
        return jpg()

    monkeypatch.setattr(fotos_da_internet, "consultar", consultar)
    monkeypatch.setattr(fotos_da_internet, "baixar", baixar)
    return consultas, baixados


FOTO = {"tipo": "foto", "imagem": "Pompey the Great.jpg", "legenda": "POMPEU", "em": ":pompeu", "y": 900}


def test_a_foto_vem_do_commons_com_o_credito(tmp_path, commons):
    consultas, baixados = commons
    validar(tmp_path, [FOTO])
    validar(tmp_path, [FOTO])  # de novo: não baixa outra vez

    assert len(baixados) == 1
    creditos = json.loads((tmp_path / "fotos" / "creditos.json").read_text(encoding="utf-8"))
    item = creditos["Pompey the Great.jpg"]
    assert item["licenca"] == "Public domain" and item["autor"] == "Desconhecido"  # sem o HTML do Commons
    assert (tmp_path / "fotos" / item["arquivo"]).is_file()


def test_aceita_o_prefixo_file(tmp_path, commons):
    validar(tmp_path, [{**FOTO, "imagem": "File:Galera romana.jpg"}])

    assert "Galera romana.jpg" in json.loads((tmp_path / "fotos" / "creditos.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("imagem, trecho", [
    ("Foto proibida.jpg", "licença"),
    ("Nao existe.jpg", "Commons"),
])
def test_foto_sem_licenca_livre_ou_que_nao_existe_e_barrada(tmp_path, commons, imagem, trecho):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, [{**FOTO, "imagem": imagem}])

    assert imagem in str(e.value) and trecho in str(e.value)
    assert not (tmp_path / "fotos" / "creditos.json").exists() or imagem not in (tmp_path / "fotos" / "creditos.json").read_text(encoding="utf-8")


def test_no_maximo_3_fotos_o_mapa_continua_o_centro(tmp_path, commons):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, [{**FOTO, "em": f"S01+{i}"} for i in range(4)])

    assert "no máximo 3" in str(e.value)


@pytest.mark.parametrize("cena, trecho", [
    ({"luz": "neon"}, "luz"),
    ({"ambiente": "confete"}, "ambiente"),
])
def test_luz_e_ambiente_que_o_motor_nao_tem_sao_barrados(tmp_path, cena, trecho):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, **cena)

    assert trecho in str(e.value)


def test_luz_ambiente_e_impacto_passam(tmp_path):
    projeto = validar(tmp_path, [{"tipo": "impacto", "em": ":mar"}], luz="noite", ambiente="brasas")

    assert projeto["cenas"][0]["luz"] == "noite" and projeto["cenas"][0]["elementos"][0]["tipo"] == "impacto"


def test_o_pacote_leva_o_credito_das_fotos_que_o_video_usa(tmp_path, commons):
    """A licença CC BY pede o crédito do autor: o pedido do pacote leva a linha de cada foto usada (e só delas)."""
    from servidor.etapas import Etapas
    validar(tmp_path, [{**FOTO, "imagem": "Galera romana.jpg"}])
    assert Etapas._creditos_das_fotos(tmp_path).startswith("Galera romana.jpg: Fulano, CC BY-SA 4.0, https://")

    validar(tmp_path, [])  # o projeto mudou e não usa mais a foto
    assert Etapas._creditos_das_fotos(tmp_path) == ""


def test_tratamento_da_foto_que_nao_existe_e_barrado(tmp_path, commons):
    with pytest.raises(ProjetoInvalido) as e:
        validar(tmp_path, [{**FOTO, "tratamento": "neon"}])

    assert "tratamento" in str(e.value)
