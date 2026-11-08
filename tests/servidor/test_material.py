"""Tarefa 20: o vídeo feito com o meu material (decisões Q37 a Q39). O envio pela tela, a lista e a etapa 6M, que mede
cada mídia e transcreve as falas com o tempo de cada palavra."""
from pathlib import Path

from PIL import Image

from tests.servidor.apoio import cliente, montar, wav_mudo
from tests.servidor.test_fila_e_roteiro import criar_canal, esperar, etapa


def video_de_material(c, tmp_path, canal: dict | None = None) -> dict:
    canal = canal or criar_canal(c, tmp_path)
    r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Minha viagem a Roma", "jeito": "material"})
    assert r.status_code == 201, r.text
    return r.json()


def enviar(c, video, tipo: str, nome: str, conteudo: bytes):
    return c.put(f"/api/videos/{video['id']}/material/{tipo}/{nome}", content=conteudo)


def test_enviar_pela_tela_grava_na_subpasta_sem_sobrescrever(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = video_de_material(c, tmp_path)
        primeiro = enviar(c, video, "audios", "fala.wav", b"um")
        segundo = enviar(c, video, "audios", "fala.wav", b"dois")
        lista = c.get(f"/api/videos/{video['id']}/material").json()
        servido = c.get(f"/api/videos/{video['id']}/material/audios/fala (2).wav")

    pasta = Path(video["pasta"]) / "material"
    assert primeiro.status_code == 201 and primeiro.json()["nome"] == "fala.wav"
    assert segundo.json()["nome"] == "fala (2).wav"
    assert (pasta / "audios" / "fala.wav").read_bytes() == b"um" and servido.content == b"dois"
    assert lista["pasta"] == str(pasta)
    assert [(i["tipo"], i["nome"], i["tamanho"], i["medido"]) for i in lista["itens"]] == [
        ("audios", "fala (2).wav", 4, False), ("audios", "fala.wav", 2, False)]


def test_o_envio_recusa_o_que_nao_cabe(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        video = video_de_material(c, tmp_path, canal)
        de_pauta = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "De pauta"}).json()
        foto_como_audio = enviar(c, video, "audios", "praia.jpg", b"\xff\xd8")
        tipo_errado = enviar(c, video, "videos", "a.mp4", b"x")
        no_video_de_pauta = enviar(c, de_pauta, "audios", "fala.wav", b"x")
        outros = enviar(c, video, "outros", "roteiro antigo.docx", b"x")
        fugindo = enviar(c, video, "outros", "..%2F..%2Fescapou.txt", b"x")

    assert foto_como_audio.status_code == 400 and "outros" in foto_como_audio.json()["detail"]
    assert tipo_errado.status_code == 422
    assert no_video_de_pauta.status_code == 409
    assert outros.status_code == 201
    assert fugindo.status_code in (201, 404) and not (Path(video["pasta"]) / "escapou.txt").exists()
    assert not (Path(video["pasta"]).parent / "escapou.txt").exists()


def test_a_etapa_6m_mede_tudo_e_transcreve_as_falas_com_o_tempo_de_cada_palavra(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = video_de_material(c, tmp_path)
        pasta = Path(video["pasta"]) / "material"
        wav_mudo(pasta / "audios" / "abertura.wav", segundos=2.0)
        Image.new("RGB", (1920, 1080), "white").save(pasta / "fotos" / "coliseu.jpg")  # posto pelo Explorer
        c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
        c.post("/api/fila/retomar")
        esperar(c, video, 6, "concluida", limite=20)
        itens = {i["nome"]: i for i in c.get(f"/api/videos/{video['id']}/material").json()["itens"]}

    audio, foto = itens["abertura.wav"], itens["coliseu.jpg"]
    assert audio["medido"] and abs(audio["duracao"] - 2.0) < 0.1 and audio["fala"] and audio["palavras"] == 4
    assert foto["medido"] and (foto["largura"], foto["altura"]) == (1920, 1080) and not foto["fala"]
    transcricao = (pasta / "transcricoes" / "audios--abertura.wav.json").read_text(encoding="utf-8")
    assert '"inicio"' in transcricao and "Roma" in transcricao
    assert "Material medido" in (Path(video["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_6m_sem_material_ou_sem_voicestudio_explica_o_que_fazer(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        video = video_de_material(c, tmp_path)
        c.post(f"/api/etapas/{etapa(c, video, 6)['id']}/rodar")
        c.post("/api/fila/retomar")
        vazio = esperar(c, video, 6, "falhou", limite=10)

        wav_mudo(Path(video["pasta"]) / "material" / "audios" / "fala.wav")
        app.state.voicestudio_falso.ligado = False
        c.post(f"/api/etapas/{vazio['id']}/rodar")
        fechado = esperar(c, video, 6, "falhou", limite=10)

    assert "envie" in vazio["mensagem"].lower()
    assert "VoiceStudio" in fechado["mensagem"]


# ------------------------------------------------------------------ revisão em dois eixos da tarefa 20

def _ffmpeg(*args: str) -> None:
    import subprocess
    from servidor.conferencia_video import achar_ffmpeg
    r = subprocess.run([achar_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *args], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_a_6m_mede_a_gravacao_de_camera_o_celular_em_pe_e_o_mp3_com_capa(tmp_path):
    from servidor import material
    pasta = tmp_path / "video"
    material.criar_pastas(pasta)
    gravacoes, audios = pasta / "material" / "gravacoes", pasta / "material" / "audios"
    _ffmpeg("-f", "lavfi", "-i", "testsrc2=s=640x360:d=2", "-f", "lavfi", "-i", "sine=f=220:d=2",
            "-c:v", "libx264", "-c:a", "aac", "-shortest", str(gravacoes / "camera.mp4"))
    _ffmpeg("-display_rotation", "90", "-i", str(gravacoes / "camera.mp4"), "-c", "copy", str(gravacoes / "celular.mp4"))
    Image.new("RGB", (600, 600), "red").save(tmp_path / "capa.jpg")
    _ffmpeg("-f", "lavfi", "-i", "sine=f=330:d=2", "-i", str(tmp_path / "capa.jpg"), "-map", "0", "-map", "1",
            "-c:a", "libmp3lame", "-c:v", "mjpeg", "-disposition:v", "attached_pic", str(audios / "fala.mp3"))
    _ffmpeg("-f", "lavfi", "-i", "sine=f=330:d=1", str(audios / "fala.wav"))

    medido = material.medir_e_transcrever(pasta, lambda _wav: {"texto": "oi", "palavras": [{"palavra": "oi", "inicio": 0, "fim": 0.3}]},
                                          lambda _t: None)

    camera, celular, mp3 = medido["gravacoes/camera.mp4"], medido["gravacoes/celular.mp4"], medido["audios/fala.mp3"]
    assert (camera["largura"], camera["altura"]) == (640, 360) and camera["tem_som"] and camera["fala"]
    assert abs(camera["duracao"] - 2.0) < 0.15
    assert (celular["largura"], celular["altura"]) == (360, 640)  # em pé: o celular grava deitado e marca a rotação
    assert mp3["largura"] is None and mp3["tem_som"]  # a capa do MP3 não é vídeo
    transcricoes = sorted(p.name for p in (pasta / "material" / "transcricoes").iterdir())
    assert "audios--fala.mp3.json" in transcricoes and "audios--fala.wav.json" in transcricoes  # mesmo nome, outro formato


def test_o_que_a_6m_mediu_fica_mesmo_se_ela_cair_no_meio(tmp_path):
    from servidor import material
    from servidor.voicestudio import VoiceStudioFechado
    pasta = tmp_path / "video"
    material.criar_pastas(pasta)
    wav_mudo(pasta / "material" / "audios" / "a.wav")
    wav_mudo(pasta / "material" / "audios" / "b.wav")
    chamadas = []

    def transcrever(_wav):
        chamadas.append(1)
        if len(chamadas) == 2:
            raise VoiceStudioFechado()
        return {"texto": "", "palavras": []}

    try:
        material.medir_e_transcrever(pasta, transcrever, lambda _t: None)
    except VoiceStudioFechado:
        pass
    assert "audios/a.wav" in material.inventario(pasta)  # rodar de novo não mede o primeiro outra vez


def test_nome_longo_mantem_a_extensao_e_o_parcial_esquecido_some(tmp_path):
    import asyncio
    import os
    import time
    from servidor import material
    nome = material.nome_aceito("audios", "entrevista " * 30 + ".wav")
    assert nome.endswith(".wav") and len(nome) <= material.TAMANHO_DO_NOME

    pasta = tmp_path / "video"
    material.criar_pastas(pasta)
    audios = pasta / "material" / "audios"
    esquecido, recente = audios / ".aaaa1111.enviando", audios / ".bbbb2222.enviando"
    esquecido.write_bytes(b"x")
    recente.write_bytes(b"y")
    antigo = time.time() - 13 * 3600
    os.utime(esquecido, (antigo, antigo))

    async def pedacos():
        yield b"oi"

    asyncio.run(material.receber(pasta, "audios", "fala.wav", pedacos()))
    assert not esquecido.exists() and recente.exists()  # o recente pode ser um envio ainda chegando
