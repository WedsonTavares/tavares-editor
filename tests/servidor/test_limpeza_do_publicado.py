"""Tarefa 123 (22/11, pedido do Wedson): "quando eu preencher métricas com o link do vídeo postado pode apagar, inclusive o
vídeo feito [...] garantido que foi publicado aí sim pode fazer a limpeza"; e, nas escolhas: ficam só os textos das
métricas, e o resto vai para a Lixeira. A limpeza roda quando o YouTube confirma o link que você guardou (ao guardar, com a
chave, ou na leitura dos números). O vídeo "com o meu material" fica de fora: a pasta dele guarda as gravações."""
import json
from pathlib import Path

import pytest

from servidor import limpeza_do_publicado
from tests.servidor.apoio import CHAVE_BOA, ClaudeFalso, GoogleFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video

LINK = "https://youtube.com/shorts/kR4mP1r4t01"
PESADOS = ["20_Pangeia.mp4", "audio/S01.wav", "versoes/09-montagem-1/20_Pangeia.mp4", "figurinhas/mesossauro.png",
           "quadro-chave/quadro_01_009.8s.png", "quadro-chave/revisao/quadros/001_S01_001.4s.jpg", "original/video.mp4",
           "projeto.json", "capa-base-1.png", "musica/trilha.mp3"]
TEXTOS = {"roteiro.md": "## Roteiro\n\nS01: Por que o Brasil se encaixa na África?\n",
          "pacote.json": json.dumps({"titulo": "Pangeia", "descricao": "", "tags": []}),
          "uso-da-ia.json": "[]", "conversa.json": "[]", "logs/09-montagem.log": "[00:00] Começando"}


@pytest.fixture
def painel(tmp_path):
    app, sistema, _ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve"]), google=GoogleFalso())
    with cliente(app) as c:
        yield c, sistema


def video_pronto(c, tmp_path, chave=True, jeito="pauta"):
    canal = criar_canal(c, tmp_path)
    if chave:
        perfil = c.get("/api/perfis").json()[0]
        assert c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA}).status_code == 200
    if jeito == "pauta":
        video = criar_video(c, canal)
    else:
        r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Gameplay", "jeito": jeito})
        assert r.status_code == 201, r.text
        video = r.json()
    pasta = Path(video["pasta"])
    for nome in PESADOS:
        (pasta / nome).parent.mkdir(parents=True, exist_ok=True)
        (pasta / nome).write_bytes(b"0" * 1000)
    for nome, texto in TEXTOS.items():
        (pasta / nome).parent.mkdir(parents=True, exist_ok=True)
        (pasta / nome).write_text(texto, encoding="utf-8")
    return video, pasta


def sobrou(pasta: Path) -> set[str]:
    return {p.name for p in pasta.iterdir()}


def test_ler_os_numeros_do_video_publicado_manda_o_resto_para_a_lixeira(painel, tmp_path):
    c, sistema = painel
    video, pasta = video_pronto(c, tmp_path, chave=False)  # sem a chave, guardar o link não confirma nada
    assert c.put(f"/api/videos/{video['id']}/publicacao", json={"link": LINK}).status_code == 200
    assert (pasta / "20_Pangeia.mp4").exists()  # ainda sem a confirmação do YouTube
    perfil = c.get("/api/perfis").json()[0]
    c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA})

    assert c.post(f"/api/videos/{video['id']}/metricas/ler").status_code == 200

    assert sobrou(pasta) <= limpeza_do_publicado.FICAM  # só os textos das métricas
    assert {"publicacao.json", "metricas.json", "pacote.json", "roteiro.md", "logs", "CONTEXTO.md"} <= sobrou(pasta)
    na_lixeira = {p.name for p in (tmp_path / "_lixeira").iterdir()}
    assert {"20_Pangeia.mp4", "audio", "versoes", "figurinhas", "quadro-chave", "original", "projeto.json"} <= na_lixeira
    publicacao = json.loads((pasta / "publicacao.json").read_text(encoding="utf-8"))
    assert publicacao["limpo_em"] and publicacao["link"] == LINK
    metricas = c.get(f"/api/videos/{video['id']}/metricas").json()
    assert metricas["leituras"][-1]["visualizacoes"] == 528  # a aba Métricas continua lendo


def test_guardar_o_link_com_a_chave_confirma_e_limpa(painel, tmp_path):
    c, _ = painel
    video, pasta = video_pronto(c, tmp_path)

    assert c.put(f"/api/videos/{video['id']}/publicacao", json={"link": LINK}).status_code == 200

    assert not (pasta / "20_Pangeia.mp4").exists() and sobrou(pasta) <= limpeza_do_publicado.FICAM
    assert c.get(f"/api/videos/{video['id']}/metricas").json()["leituras"] == []  # a conferência não vira leitura


def test_link_que_o_youtube_nao_acha_nao_apaga_nada(painel, tmp_path):
    c, _ = painel
    video, pasta = video_pronto(c, tmp_path)

    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": "https://youtu.be/naoexiste01"})
    assert c.post(f"/api/videos/{video['id']}/metricas/ler").status_code == 404

    assert all((pasta / nome).exists() for nome in PESADOS)


def test_o_video_do_meu_material_fica_de_fora(painel, tmp_path):
    c, _ = painel
    video, pasta = video_pronto(c, tmp_path, jeito="material")

    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": LINK})
    c.post(f"/api/videos/{video['id']}/metricas/ler")

    assert all((pasta / nome).exists() for nome in PESADOS)


def test_a_limpeza_roda_uma_vez_so(painel, tmp_path):
    c, sistema = painel
    video, pasta = video_pronto(c, tmp_path)
    c.put(f"/api/videos/{video['id']}/publicacao", json={"link": LINK})
    (pasta / "novo.png").write_bytes(b"1")  # algo que apareceu depois (ninguém mais limpa sem pedir)

    c.post(f"/api/videos/{video['id']}/metricas/ler")

    assert (pasta / "novo.png").exists()
    assert len([p for p in sistema.pedidos if p[0] == "lixeira_varios"]) == 1
