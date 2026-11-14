"""Tarefa 113: o material numa pasta só. Pedido do Wedson (14/11): "eu só quero selecionar a pasta ali no painel, não quero
ficar colocando coisinha por coisinha"; "veja o padrão da pasta como ela é criada". Escolher uma pasta põe cada arquivo no
seu campo: pelas subpastas do padrão da Edilaine (video_jogo, video_apresentadora, audio_voz, fotos_e_prints, musica,
efeitos_sonoros, legendas_srt) e, fora delas, pela extensão. Os arquivos vêm por link no mesmo disco (sem copiar), nada é
sobrescrito, e o som da gameplay não é transcrito."""
import os
import subprocess
from pathlib import Path

from servidor import material
from servidor.conferencia_video import achar_ffmpeg
from tests.servidor.apoio import ClaudeFalso, cliente, montar, wav_mudo
from tests.servidor.test_dinamico_no_painel import criar_canal_dinamico
from tests.servidor.test_fila_e_roteiro import etapa
from tests.servidor.test_material import video_de_material


def padrao_da_edilaine(raiz: Path) -> Path:
    """A pasta 03_material_bruto do padrão mestre dela, com um arquivo em cada subpasta e uns soltos."""
    origem = raiz / "03_material_bruto"
    for rel in ("video_jogo/jogo.mp4", "video_apresentadora/rosto.mp4", "fotos_e_prints/print.png", "musica/trilha.mp3",
                "legendas_srt/fala.srt", "solto.mov", "solta.jpg"):
        (origem / rel).parent.mkdir(parents=True, exist_ok=True)
        (origem / rel).write_bytes(rel.encode())
    wav_mudo(origem / "audio_voz" / "fala.wav")
    wav_mudo(origem / "efeitos_sonoros" / "whoosh.wav")
    (origem / "CHECKLIST_DE_ENTREGA.md").write_text("o que gravar", encoding="utf-8")
    return origem


def test_a_pasta_no_padrao_dela_vai_cada_coisa_para_o_seu_campo(tmp_path):
    pasta_video = tmp_path / "video"
    material.criar_pastas(pasta_video)
    origem = padrao_da_edilaine(tmp_path)

    r = material.importar_pasta(pasta_video, origem)

    assert set(r["vieram"]) == {"gravacoes/jogo.mp4", "gravacoes/rosto.mp4", "audios/fala.wav", "fotos/print.png",
                                "musicas/trilha.mp3", "outros/whoosh.wav", "outros/fala.srt", "gravacoes/solto.mov",
                                "fotos/solta.jpg"}
    assert r["ignorados"] == ["CHECKLIST_DE_ENTREGA.md"]
    assert material.sem_fala(pasta_video) == {"gravacoes/jogo.mp4"}  # a gameplay: o som do jogo não é fala
    assert os.path.samefile(origem / "video_jogo" / "jogo.mp4", pasta_video / "material" / "gravacoes" / "jogo.mp4")


def test_escolher_a_pasta_de_novo_nao_duplica_nem_sobrescreve(tmp_path):
    pasta_video = tmp_path / "video"
    material.criar_pastas(pasta_video)
    origem = padrao_da_edilaine(tmp_path)
    (pasta_video / "material" / "fotos" / "print.png").write_bytes(b"a que ja estava")

    material.importar_pasta(pasta_video, origem)
    de_novo = material.importar_pasta(pasta_video, origem)

    assert de_novo["vieram"] == [] and "fotos/print.png" in de_novo["ja_estavam"]
    assert (pasta_video / "material" / "fotos" / "print.png").read_bytes() == b"a que ja estava"


def test_a_6m_nao_transcreve_o_som_da_gameplay(tmp_path):
    origem = tmp_path / "pasta"
    (origem / "video_jogo").mkdir(parents=True)
    subprocess.run([achar_ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:d=2:r=30", "-f", "lavfi", "-i",
                    "sine=d=2", "-shortest", str(origem / "video_jogo" / "jogo.mp4")], check=True)
    wav_mudo(origem / "audio_voz" / "fala.wav", segundos=1.0)
    pasta_video = tmp_path / "video"
    material.criar_pastas(pasta_video)
    material.importar_pasta(pasta_video, origem)
    transcritos = []

    def transcrever(wav):
        transcritos.append(wav)
        return {"texto": "oi", "palavras": [{"palavra": "oi", "inicio": 0.1, "fim": 0.3}]}

    medido = material.medir_e_transcrever(pasta_video, transcrever, lambda _t: None)

    assert len(transcritos) == 1 and medido["audios/fala.wav"]["fala"]
    assert medido["gravacoes/jogo.mp4"]["tem_som"] and not medido["gravacoes/jogo.mp4"]["fala"]


def test_escolher_a_pasta_no_painel_traz_tudo_e_poe_a_6m_na_fila(tmp_path):
    app, sistema, _ = montar(tmp_path, claude=ClaudeFalso(cenarios=["falha"]))
    origem = padrao_da_edilaine(tmp_path)
    sistema.pasta_para_escolher = origem
    with cliente(app) as c:
        video = video_de_material(c, tmp_path, criar_canal_dinamico(c, tmp_path))
        nao_escolhida = c.post(f"/api/videos/{video['id']}/material/pasta", json={"pasta": str(tmp_path / "outra")})
        escolhida = c.post("/api/sistema/escolher-pasta", json={"sugestao": None}).json()["pasta"]
        r = c.post(f"/api/videos/{video['id']}/material/pasta", json={"pasta": escolhida})
        seis = etapa(c, video, 6)

    assert nao_escolhida.status_code == 403  # só a pasta que você escolheu na janela
    assert r.status_code == 200, r.text
    assert "gravacoes/jogo.mp4" in r.json()["vieram"] and r.json()["ignorados"] == ["CHECKLIST_DE_ENTREGA.md"]
    assert seis["estado"] in ("na_fila", "rodando", "falhou", "concluida")  # a 6M entrou na fila sozinha
