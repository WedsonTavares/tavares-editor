"""Trazer o Roma em Mapas (tarefa 15): o Short 01 pronto e as pautas 02 a 06 vêm da pasta Videos Dark Tavares, que fica intacta."""
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from tests.servidor.apoio import wav_mudo
from tests.servidor.test_estudio import criar_perfil

RAIZ = Path(__file__).resolve().parents[2]
REFERENCIA = RAIZ / "referencia" / "canal2-roma-em-mapas"
TITULO = "Como Roma acabou com os piratas em 3 meses?"


@pytest.fixture
def origem(tmp_path):
    """A pasta do pcprincipal, com o que não pode vir junto: o canal da Bíblia, o motor, os .bat e os temporários."""
    raiz = tmp_path / "Desktop" / "Videos Dark Tavares"
    (raiz / "Canal 1 — A Bíblia e as tradições brasileiras").mkdir(parents=True)
    (raiz / "Canal 1 — A Bíblia e as tradições brasileiras" / "roteiro.md").write_text("Bíblia", encoding="utf-8")
    (raiz / "Video 01 - Missa de 7 dia").mkdir()
    (raiz / "Video 01 - Missa de 7 dia" / "montar_video.py").write_text("# bíblia", encoding="utf-8")
    canal = raiz / "Canal 2 - Roma em Mapas"
    canal.mkdir()
    for nome in ("PAUTAS.md", "CREDITOS.md", "LEIA-ME.md", "gerar_projeto_01.py"):
        shutil.copy2(REFERENCIA / nome, canal / nome)
    (canal / "motor").mkdir()
    (canal / "motor" / "mapa_shorts.py").write_text("# motor antigo", encoding="utf-8")
    short = canal / "Short 01 - Piratas"
    short.mkdir()
    for nome in ("projeto.json", "roteiro.md", "GERAR_SHORT.bat", "PREVIA_RAPIDA.bat"):
        shutil.copy2(REFERENCIA / "Short 01 - Piratas" / nome, short / nome)
    (short / "descricao.txt").write_text("TÍTULO\nRascunho antigo\n", encoding="utf-8")  # a revisada está no painel
    (short / "musica").mkdir()
    (short / "musica" / "LEIA.txt").write_text("Ponha a música aqui.", encoding="utf-8")
    (short / "musica" / "conquest.mp3").write_bytes(b"ID3 musica da biblioteca do youtube")
    for cena in ("S01", "S02"):
        wav_mudo(short / "audio" / f"{cena}.wav")
        (short / "audio" / f"{cena}.json").write_text('{"palavras": []}', encoding="utf-8")
    (short / "Short01_Piratas.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42 video publicado")
    (short / "legendas.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nRoma\n", encoding="utf-8")
    (short / "_montagem").mkdir()
    (short / "_montagem" / "q00001.jpg").write_bytes(b"jpg")
    return raiz


def retrato(pasta: Path) -> dict:
    return {str(p.relative_to(pasta)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            for p in sorted(pasta.rglob("*")) if p.is_file()}


def trazer(painel, perfil, pasta: Path):
    painel.sistema.pasta_para_escolher = pasta
    painel.cliente.post("/api/sistema/escolher-pasta", json={})
    return painel.cliente.post(f"/api/perfis/{perfil['id']}/trazer-roma-em-mapas", json={"origem": str(pasta)})


def test_traz_o_canal_com_o_short_01_pronto(painel, origem):
    perfil = criar_perfil(painel)

    r = trazer(painel, perfil, origem)

    assert r.status_code == 201, r.text
    nichos = painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"]
    assert [n["nome"] for n in nichos] == ["História e impérios em mapas"]
    canal = nichos[0]["canais"][0]
    assert (canal["numero"], canal["nome"], canal["estilo"], canal["formato"]) == (1, "Roma em Mapas", "mapa", "vertical")
    assert canal["voz"]["id"] == "7de80535" and "MapExtraa" in canal["canal_modelo"]
    videos = painel.cliente.get(f"/api/canais/{canal['id']}/videos").json()
    assert [(v["numero"], v["titulo"], Path(v["pasta"]).name) for v in videos] == [(1, TITULO, "01 - Piratas")]
    estados = {e["numero"]: e["estado"] for e in painel.cliente.get(f"/api/videos/{videos[0]['id']}/etapas").json()}
    assert all(estados[n] == "concluida" for n in range(6, 12))
    assert estados[12] == "pronta"


def test_o_video_vem_com_o_que_foi_publicado(painel, origem):
    perfil = criar_perfil(painel)
    trazer(painel, perfil, origem)
    canal = painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"][0]["canais"][0]
    video = painel.cliente.get(f"/api/canais/{canal['id']}/videos").json()[0]
    pasta = Path(video["pasta"])

    for nome in ("projeto.json", "roteiro.md", "legendas.srt", "Short01_Piratas.mp4", "musica/conquest.mp3", "audio/S01.wav", "audio/S01.json"):
        assert (pasta / nome).is_file(), nome
    assert (pasta / "descricao.txt").read_text(encoding="utf-8") == (REFERENCIA / "Short 01 - Piratas" / "descricao.txt").read_text(encoding="utf-8")
    assert (pasta / "descricao-origem.txt").read_text(encoding="utf-8").startswith("TÍTULO\nRascunho")
    assert json.loads((pasta / "audio" / "S01.meta.json").read_text(encoding="utf-8"))["voz"] == "7de80535"
    assert not list(pasta.glob("*.bat")) and not (pasta / "_montagem").exists()
    pacote = painel.cliente.get(f"/api/videos/{video['id']}/pacote").json()
    assert pacote["titulo"] == TITULO and "pompeu" in pacote["tags"]
    assert painel.cliente.get(f"/api/videos/{video['id']}/video").status_code == 200
    metricas = json.loads((pasta / "metricas.json").read_text(encoding="utf-8"))
    assert (metricas[0]["visualizacoes"], metricas[0]["inscritos_ganhos"]) == (528, 7)


def test_o_canal_fica_com_as_pautas_os_resultados_e_a_musica(painel, origem):
    perfil = criar_perfil(painel)
    trazer(painel, perfil, origem)
    canal = Path(painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"][0]["canais"][0]["pasta"])

    pautas = json.loads((canal / "pautas.json").read_text(encoding="utf-8"))
    assert [(p["numero"], p["aprovada"]) for p in pautas] == [(n, True) for n in range(2, 7)]
    assert pautas[0]["titulo"] == "Como Roma transformou dois lagos numa base naval?"
    assert "Agripa" in pautas[0]["notas"]
    contexto = (canal / "CONTEXTO.md").read_text(encoding="utf-8")
    assert "528" in contexto and "13 ZONAS" in contexto and "Pautas aprovadas" in contexto
    assert "HANDOFF" not in contexto and "tarefa 15" not in contexto  # notas de desenvolvimento não vão para o Claude
    assert contexto.rstrip().splitlines()[-1].startswith("- ")  # o registro continua no fim, para as etapas anexarem
    assert (canal / "musica" / "conquest.mp3").is_file()
    assert (canal / "PAUTAS.md").is_file() and (canal / "RESULTADOS.md").is_file()


def test_cada_arquivo_e_conferido_por_hash_e_o_relatorio_fica_no_canal(painel, origem):
    perfil = criar_perfil(painel)
    r = trazer(painel, perfil, origem)
    canal = Path(painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"][0]["canais"][0]["pasta"])

    relatorio = (canal / "migracao-relatorio.md").read_text(encoding="utf-8")
    mp4 = hashlib.sha256((origem / "Canal 2 - Roma em Mapas" / "Short 01 - Piratas" / "Short01_Piratas.mp4").read_bytes()).hexdigest()
    assert mp4 in relatorio and "videos/01 - Piratas/Short01_Piratas.mp4" in relatorio
    assert r.json()["arquivos"] >= 10 and r.json()["relatorio"] == str(canal / "migracao-relatorio.md")


def test_a_origem_fica_intacta(painel, origem):
    antes = retrato(origem)

    trazer(painel, criar_perfil(painel), origem)

    assert retrato(origem) == antes


def test_nem_o_motor_nem_a_biblia_vem_junto(painel, origem):
    perfil = criar_perfil(painel)
    trazer(painel, perfil, origem)

    estudio = Path(perfil["pasta_estudio"])
    nomes = [p.name for p in estudio.rglob("*")]
    assert "mapa_shorts.py" not in nomes and "gerar_projeto_01.py" not in nomes and "motor" not in nomes
    assert not any("Bíblia" in n or "Missa" in n for n in nomes)


def test_rodar_de_novo_nao_duplica(painel, origem):
    perfil = criar_perfil(painel)
    trazer(painel, perfil, origem)

    r = trazer(painel, perfil, origem)

    assert r.status_code == 409 and "já foi trazido" in r.json()["detail"]
    nichos = painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"]
    assert len(nichos) == 1 and len(nichos[0]["canais"]) == 1
    assert painel.cliente.get(f"/api/perfis/{perfil['id']}/trazer-roma-em-mapas").json()["feita"] is True


def test_antes_de_trazer_a_tela_sabe_que_falta_e_onde_a_pasta_costuma_estar(painel, origem):
    perfil = criar_perfil(painel)

    situacao = painel.cliente.get(f"/api/perfis/{perfil['id']}/trazer-roma-em-mapas").json()

    assert situacao["feita"] is False and situacao["sugestao"] == str(origem)


def test_a_propria_pasta_do_canal_tambem_serve(painel, origem):
    r = trazer(painel, criar_perfil(painel), origem / "Canal 2 - Roma em Mapas")

    assert r.status_code == 201, r.text


def test_pasta_sem_o_roma_em_mapas_explica(painel, tmp_path):
    (tmp_path / "Outra").mkdir()

    r = trazer(painel, criar_perfil(painel), tmp_path / "Outra")

    assert r.status_code == 400 and "Canal 2 - Roma em Mapas" in r.json()["detail"]


def test_pasta_que_nao_veio_da_janela_e_recusada(painel, origem):
    perfil = criar_perfil(painel)

    r = painel.cliente.post(f"/api/perfis/{perfil['id']}/trazer-roma-em-mapas", json={"origem": str(origem)})

    assert r.status_code == 403


def test_o_perfil_da_esposa_nao_ve_o_canal_trazido(painel, origem):
    trazer(painel, criar_perfil(painel), origem)
    esposa = criar_perfil(painel, "Dini")

    assert painel.cliente.get(f"/api/perfis/{esposa['id']}/estudio").json()["nichos"] == []
    assert painel.cliente.get(f"/api/perfis/{esposa['id']}/trazer-roma-em-mapas").json()["feita"] is False
