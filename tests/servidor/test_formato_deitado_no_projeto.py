"""Tarefa 98, o 3.0: o projeto do vídeo longo deitado. O "formato": "deitado" vale só no Atlas 2.0 (a qualidade que o
3.0 leva para a tela deitada), e a foto em tela cheia só no deitado: os Shorts continuam como estão."""
import json

import pytest

from servidor.projeto_mapa import ProjetoInvalido, validar_e_completar

VOZ = {"perfil": "4733a968", "nome": "Voz Lupa no Mapa", "idioma": "pt"}
FOTO_CHEIA = {"tipo": "foto", "imagem": "Porto de Antofagasta.jpg", "tela_cheia": True, "em": ":porto"}


def validar(tmp_path, *elementos, tema="atlas2", formato="deitado"):
    arquivo = tmp_path / "projeto.json"
    bruto = {"titulo": "Bolívia", "cenas": [{"id": "S01", "texto": "O porto de Antofagasta era da Bolívia.",
                                             "camera": [-70.4, -23.6, 3.0], "elementos": list(elementos)}]}
    if formato:
        bruto["formato"] = formato
    arquivo.write_text(json.dumps(bruto, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "fotos").mkdir(exist_ok=True)
    (tmp_path / "fotos" / "creditos.json").write_text(json.dumps({"Porto de Antofagasta.jpg": {"arquivo": "p.jpg"}}),
                                                      encoding="utf-8")
    (tmp_path / "fotos" / "p.jpg").write_bytes(b"jpg")
    return validar_e_completar(arquivo, VOZ, "01_Bolivia.mp4", tema, formato=formato)


def test_o_deitado_do_atlas_2_passa_com_a_foto_em_tela_cheia(tmp_path, monkeypatch):
    from servidor import fotos_da_internet
    monkeypatch.setattr(fotos_da_internet, "trazer", lambda pasta, projeto: [])  # a foto já está na pasta

    projeto = validar(tmp_path, FOTO_CHEIA)

    assert projeto["formato"] == "deitado" and projeto["cenas"][0]["elementos"][0]["tela_cheia"] is True


def test_o_deitado_e_so_do_atlas_2(tmp_path, monkeypatch):
    from servidor import fotos_da_internet
    monkeypatch.setattr(fotos_da_internet, "trazer", lambda pasta, projeto: [])

    with pytest.raises(ProjetoInvalido, match="Atlas 2.0"):
        validar(tmp_path, tema="atlas")


def test_a_foto_em_tela_cheia_e_so_do_video_deitado(tmp_path, monkeypatch):
    from servidor import fotos_da_internet
    monkeypatch.setattr(fotos_da_internet, "trazer", lambda pasta, projeto: [])

    with pytest.raises(ProjetoInvalido, match="tela cheia"):
        validar(tmp_path, FOTO_CHEIA, formato=None)


def test_o_short_nunca_sai_deitado_mesmo_que_o_claude_escreva(tmp_path, monkeypatch):
    """O pedido do Wedson (13/11): "cuidado pra n afetar o atlas 2.0 short". O formato é do painel: no Short, o
    "formato" que o Claude escrever no projeto sai, e o Short continua em pé."""
    from servidor import fotos_da_internet
    monkeypatch.setattr(fotos_da_internet, "trazer", lambda pasta, projeto: [])
    arquivo = tmp_path / "projeto.json"
    arquivo.write_text(json.dumps({"titulo": "Bolívia", "formato": "deitado", "cenas": [
        {"id": "S01", "texto": "A Bolívia fica no meio.", "camera": [-64.8, -17.0, 1.2], "elementos": []}]}), encoding="utf-8")

    projeto = validar_e_completar(arquivo, VOZ, "01_Bolivia.mp4", "atlas2")

    assert "formato" not in projeto
    assert "formato" not in json.loads(arquivo.read_text(encoding="utf-8"))
