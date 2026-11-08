"""Tarefa 21: o esquema do roteiro de edição (roteiro-de-edicao.json), que o motor de edição monta e a decupagem
(tarefa 22) escreve. O erro sai em português, com o trecho e o campo, para o Claude ou você corrigir."""
import json

import pytest

from servidor import material
from servidor.roteiro_de_edicao import RoteiroInvalido, validar
from tests.servidor.apoio import wav_mudo


def pasta_com_material(tmp_path):
    pasta = tmp_path / "video"
    material.criar_pastas(pasta)
    wav_mudo(pasta / "material" / "audios" / "fala.wav", segundos=4.0)
    (pasta / "material" / "gravacoes" / "camera.mp4").write_bytes(b"x")
    (pasta / "material" / "fotos" / "coliseu.jpg").write_bytes(b"x")
    (pasta / "material" / "musicas" / "trilha.mp3").write_bytes(b"x")
    return pasta


ROTEIRO = {
    "titulo": "Minha viagem a Roma", "formato": "vertical",
    "musica": {"arquivo": "musicas/trilha.mp3", "volume": 0.1},
    "trechos": [
        {"id": "T01", "arquivo": "gravacoes/camera.mp4", "inicio": 1.0, "fim": 6.5, "motivo": "a chegada",
         "zoom": [{"em": 2.0, "dur": 1.0, "escala": 1.2}],
         "apoio": [{"arquivo": "fotos/coliseu.jpg", "em": 0.5, "dur": 2.0, "layout": "cima"}]},
        {"id": "T02", "arquivo": "fotos/coliseu.jpg", "dur": 2.5},
        {"id": "T03", "arquivo": "audios/fala.wav", "inicio": 0, "fim": 3.5, "legenda": False},
    ],
}


def gravar(pasta, roteiro):
    (pasta / "roteiro-de-edicao.json").write_text(json.dumps(roteiro, ensure_ascii=False), encoding="utf-8")


def test_roteiro_certo_passa_e_diz_a_duracao_de_cada_trecho(tmp_path):
    pasta = pasta_com_material(tmp_path)
    gravar(pasta, ROTEIRO)

    roteiro = validar(pasta)

    assert [t.duracao for t in roteiro.trechos] == [5.5, 2.5, 3.5]
    assert roteiro.saida == "Minha_viagem_a_Roma.mp4"  # sem "arquivo_saida", o nome sai do título
    assert roteiro.estilo_da_legenda.destaque == "#FFD400"  # sem pedido, a legenda padrão


@pytest.mark.parametrize("mudanca, achado", [
    (lambda r: r["trechos"][0].update(fim=0.5), "T01"),                               # fim antes do início
    (lambda r: r["trechos"][1].pop("dur"), "T02"),                                    # foto sem duração
    (lambda r: r["trechos"][0].update(arquivo="gravacoes/sumiu.mp4"), "sumiu.mp4"),   # arquivo que não está no material
    (lambda r: r["trechos"][0]["zoom"][0].update(em=5.0), "zoom"),                    # zoom passa do fim do trecho
    (lambda r: r["trechos"][0]["apoio"][0].update(layout="lado"), "layout"),          # layout que o motor não tem
    (lambda r: r["trechos"][2].update(fim=9.0), "4.0"),                               # passa da duração medida na 6M
    (lambda r: r.update(formato="quadrado"), "formato"),
    (lambda r: r["trechos"][0].update(zom=[]), "zom"),                                # campo com erro de digitação
    (lambda r: r.update(trechos=[]), "trechos: não pode ficar vazio"),
    (lambda r: r.update(formato="quadrado"), "formato: tem de ser 'vertical' ou 'longo'"),  # em português
    (lambda r: r["trechos"][0].update(zom=[]), "campo que o motor não conhece"),
    (lambda r: r["trechos"][0]["apoio"][0].update(arquivo="musicas/trilha.mp3"), "foto ou vídeo"),  # música como apoio
    (lambda r: r["trechos"][1].update(arquivo="/etc/hosts.jpg"), "dentro de material/"),            # caminho absoluto
    (lambda r: r.update(verticais=[{"id": "V01", "titulo": "X", "trechos": ["T09"]}]), "T09"),
    (lambda r: r.update(legenda={"destaque": "verde"}), "#RRGGBB"),
])
def test_roteiro_errado_e_recusado_com_o_motivo_em_portugues(tmp_path, mudanca, achado):
    import copy
    pasta = pasta_com_material(tmp_path)
    material.medir_e_transcrever(pasta, lambda _w: {"texto": "", "palavras": []}, lambda _t: None)
    roteiro = copy.deepcopy(ROTEIRO)
    mudanca(roteiro)
    gravar(pasta, roteiro)

    with pytest.raises(RoteiroInvalido) as erro:
        validar(pasta)
    assert achado in str(erro.value)


def test_o_estilo_da_legenda_e_os_cortes_entram_no_roteiro(tmp_path):
    pasta = pasta_com_material(tmp_path)
    roteiro = {**ROTEIRO, "legenda": {"destaque": "#22CC55", "palavras_por_vez": 1},
               "cortes": [{"arquivo": "audios/fala.wav", "inicio": 3.5, "fim": 4.0, "motivo": "silêncio"}],
               "verticais": [{"id": "V01", "titulo": "A chegada", "trechos": ["T01"]}]}
    gravar(pasta, roteiro)

    lido = validar(pasta)

    assert lido.estilo_da_legenda.destaque == "#22CC55" and lido.estilo_da_legenda.cor == "#FFFFFF"  # o resto, padrão
    assert lido.cortes[0].motivo == "silêncio" and lido.verticais[0].trechos == ["T01"]
