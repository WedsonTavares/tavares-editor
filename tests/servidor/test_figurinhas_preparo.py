"""Tarefa 61b: de onde vêm as figurinhas e os retratos do visual Atlas. A foto real vem do Wikimedia Commons (nome e licença
conferidos, como a foto de hoje); o objeto ou o desenho é gerado no ComfyUI (FLUX) pelo pedido em inglês; o BiRefNet recorta.
O painel liga o ComfyUI só para isso e desliga no fim (ele ocupa 17 GB de memória). Aqui o ComfyUI e o Commons são de
mentira."""
import io
import json
from pathlib import Path

import pytest
from PIL import Image

from servidor import figurinhas, fotos_da_internet
from tests.servidor.apoio import ClaudeFalso, ComfyUIFalso, MotorFalso, cliente, montar
from tests.servidor.test_quadro_chave import ate_o_quadro_chave
from tests.servidor.test_fila_e_roteiro import esperar

PIMENTA = "a cartoon red chili pepper, 3D render, plain white background"
KARL = "Karl Bushby 2014.jpg"


def projeto_com(*elementos):
    return {"titulo": "Andarilho", "cenas": [{"id": "S01", "texto": "Ele saiu do Chile andando.", "camera": [-70.0, -40.0, 1.0],
                                              "elementos": list(elementos)}]}


@pytest.fixture
def commons(monkeypatch):
    """Um Commons de mentira: a foto do Karl existe com CC BY-SA; a "Proibida.jpg" é NC."""
    jpeg = io.BytesIO(); Image.new("RGB", (800, 1200), (120, 80, 40)).save(jpeg, "JPEG"); jpeg = jpeg.getvalue()
    infos = {KARL: {"url": "https://x/karl.jpg", "pagina": "https://commons.wikimedia.org/wiki/File:Karl", "licenca": "CC BY-SA 4.0",
                    "autor": "Fulano"},
             "Proibida.jpg": {"url": "https://x/p.jpg", "pagina": "p", "licenca": "CC BY-NC 2.0", "autor": "Beltrano"}}
    monkeypatch.setattr(fotos_da_internet, "consultar", lambda nome: infos.get(nome))
    monkeypatch.setattr(fotos_da_internet, "baixar", lambda url: jpeg)
    monkeypatch.setattr(fotos_da_internet, "parecidos", lambda nome: ["Karl Bushby 2014.jpg"])


def test_o_desenho_e_gerado_recortado_e_guardado_uma_vez(tmp_path):
    comfy = ComfyUIFalso()
    projeto = projeto_com({"tipo": "figurinha", "gerar": PIMENTA})

    assert figurinhas.preparar(tmp_path, projeto, comfy) == []
    assert figurinhas.preparar(tmp_path, projeto, comfy) == []  # na revisão, não gera de novo

    item = figurinhas.ler_registro(tmp_path)["gerar:" + PIMENTA]
    assert Image.open(tmp_path / "figurinhas" / item["arquivo"]).mode == "RGBA"
    assert [c[0] for c in comfy.chamadas] == ["liga", "gerar", "desliga"]  # liga só para isso e desliga no fim


def test_a_foto_do_commons_vira_figurinha_recortada_e_o_retrato_usa_a_foto(tmp_path, commons):
    comfy = ComfyUIFalso()
    projeto = projeto_com({"tipo": "figurinha", "imagem": "File:" + KARL, "tela_cheia": True},
                          {"tipo": "retrato", "imagem": KARL, "pos": [-70.0, -50.0]})

    assert figurinhas.preparar(tmp_path, projeto, comfy) == []

    item = figurinhas.ler_registro(tmp_path)[KARL]
    assert (tmp_path / "figurinhas" / item["original"]).is_file() and item["arquivo"].endswith(".png")
    assert item["licenca"] == "CC BY-SA 4.0" and item["autor"] == "Fulano"
    assert [c[0] for c in comfy.chamadas] == ["liga", "recortar", "desliga"]  # a mesma foto serve aos dois
    assert "Karl Bushby 2014.jpg: Fulano, CC BY-SA 4.0" in figurinhas.para_a_descricao(tmp_path, projeto)


def test_so_o_retrato_nao_liga_o_comfyui(tmp_path, commons):
    comfy = ComfyUIFalso()

    assert figurinhas.preparar(tmp_path, projeto_com({"tipo": "retrato", "imagem": KARL, "pos": [-70.0, -50.0]}), comfy) == []
    assert comfy.chamadas == []


@pytest.mark.parametrize("elemento, trecho", [
    ({"tipo": "figurinha", "imagem": "Proibida.jpg"}, "licença 'CC BY-NC 2.0'"),
    ({"tipo": "figurinha", "imagem": "Karl Bushbi.jpg"}, "parecidos: Karl Bushby 2014.jpg"),
])
def test_a_foto_que_nao_serve_volta_para_a_ia_com_o_motivo(tmp_path, commons, elemento, trecho):
    comfy = ComfyUIFalso()

    problemas = figurinhas.preparar(tmp_path, projeto_com(elemento), comfy)

    assert any(trecho in p for p in problemas)
    assert comfy.chamadas == []  # a foto errada volta antes de gastar tempo no ComfyUI


def test_sem_comfyui_o_aviso_sai_em_portugues(tmp_path):
    with pytest.raises(figurinhas.SemComfyUI) as erro:
        figurinhas.preparar(tmp_path, projeto_com({"tipo": "figurinha", "gerar": PIMENTA}), ComfyUIFalso(instalado=False))

    assert "ComfyUI" in str(erro.value) and "D:" in str(erro.value)


def test_desenhos_demais_num_video_voltam_para_a_ia(tmp_path):
    elementos = [{"tipo": "figurinha", "gerar": f"a cartoon object number {i}, plain white background"}
                 for i in range(figurinhas.GERADAS_NO_MAXIMO + 1)]

    problemas = figurinhas.preparar(tmp_path, projeto_com(*elementos), ComfyUIFalso())

    assert any("no máximo" in p for p in problemas)


def test_o_quadro_chave_do_atlas_prepara_as_figurinhas_antes_do_motor(tmp_path):
    projeto = projeto_com({"tipo": "figurinha", "gerar": PIMENTA, "pos": {"x": 540, "y": 900}, "em": ":chile"})
    comfy = ComfyUIFalso()
    app, *_ = montar(tmp_path, claude=ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto), motores=MotorFalso(),
                     comfyui=comfy)
    with cliente(app) as c:
        canal = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{canal['id']}/nichos", json={"nome": "Geografia"}).json()
        from tests.servidor.test_fila_e_roteiro import CANAL, criar_video, rodar_roteiro
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
        c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        esperar(c, video, 7, "esperando_aprovacao")

    assert "gerar:" + PIMENTA in figurinhas.ler_registro(Path(video["pasta"]))
    assert [c[0] for c in comfy.chamadas] == ["liga", "gerar", "desliga"]


def test_sem_memoria_para_o_flux_a_etapa_para_com_o_aviso_e_nao_degrada(tmp_path):
    """11/11: com o VoiceStudio aberto sobravam uns 12 GB, e o FLUX precisa de uns 20; o ComfyUI caiu e levou memória do PC
    junto. Agora ele nem liga, e o aviso vai para o Wedson: a IA não troca a figurinha por ícone escondido."""
    with pytest.raises(figurinhas.SemComfyUI) as erro:
        figurinhas.preparar(tmp_path, projeto_com({"tipo": "figurinha", "gerar": PIMENTA}), ComfyUIFalso(sem_memoria=True))

    assert "memória" in str(erro.value)


def test_o_quadro_chave_sem_memoria_para_e_avisa_o_wedson(tmp_path):
    projeto = projeto_com({"tipo": "figurinha", "gerar": PIMENTA, "pos": {"x": 540, "y": 900}})
    claude = ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto)
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), comfyui=ComfyUIFalso(sem_memoria=True))
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Geografia"}).json()
        from tests.servidor.test_fila_e_roteiro import CANAL, criar_video, rodar_roteiro
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
        c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        falha = esperar(c, video, 7, "falhou")

    assert "memória" in falha["mensagem"] and "ComfyUI" in falha["mensagem"]
    assert len(claude.chamadas) == 2  # o roteiro e o projeto: o problema não voltou para a IA trocar a figurinha


def test_a_memoria_conta_o_que_a_paginacao_ainda_pode_crescer():
    """11/11: com o VoiceStudio aberto sobravam 15,2 GB, e a trava recusava; mas a paginação do C: cresce sozinha de 16 até
    40 GB. Agora conta a folga até o máximo configurado, sem passar do espaço livre no disco."""
    from servidor.comfyui import GB, folga_da_paginacao

    no_c = [r"C:\pagefile.sys 16384 40960"]
    assert folga_da_paginacao(no_c, 16 * GB, lambda d: 124 * GB) == 24 * GB  # cresce até os 40 GB
    assert folga_da_paginacao(no_c, 16 * GB, lambda d: 10 * GB) == 8 * GB    # o disco quase cheio limita
    assert folga_da_paginacao([r"?:\pagefile.sys"], 16 * GB, lambda d: 124 * GB) == 0  # a do Windows: incerta, não conta
    assert folga_da_paginacao([r"C:\pagefile.sys 0 0"], 16 * GB, lambda d: 124 * GB) == 0


def test_o_comfyui_liga_sem_travar_a_memoria(tmp_path):
    """15/11, o quadro-chave do vídeo 04 do Lupa: o FLUX não carregou, porque o Windows recusou travar 13 GB de memória
    (erro 1450, "recursos insuficientes"). Sem a memória travada, o modelo carrega uns segundos mais devagar e não
    depende dela."""
    from servidor.comfyui import ComfyUILocal

    comando = ComfyUILocal(tmp_path).comando()

    assert "--disable-pinned-memory" in comando and "--disable-auto-launch" in comando
    assert comando[-2:] != ["--port", "8188"] or "--listen" in comando  # o resto continua igual


PEDIDO_DO_QUADRO_CHAVE = "Você está na pasta de um vídeo do painel Tavares Editor (Fábrica de Vídeos Dark), estilo mapa."


def test_rodar_de_novo_depois_da_falha_do_comfyui_reaproveita_o_projeto(tmp_path):
    """15/11, o mesmo quadro-chave: o projeto do Claude ficou pronto e o ComfyUI falhou no primeiro desenho. Rodar de novo
    pedia o projeto inteiro ao Claude outra vez (mais uns minutos do limite da conta). Com o mesmo roteiro e sem
    reprovação, o painel reaproveita o projeto e refaz só os desenhos."""
    projeto = projeto_com({"tipo": "figurinha", "gerar": PIMENTA, "pos": {"x": 540, "y": 900}})
    claude = ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto)
    comfy = ComfyUIFalso(sem_memoria=True)
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), comfyui=comfy)
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Geografia"}).json()
        from tests.servidor.test_fila_e_roteiro import CANAL, criar_video, rodar_roteiro
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
        c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        falha = esperar(c, video, 7, "falhou")
        pedidos_antes = sum(PEDIDO_DO_QUADRO_CHAVE in ch.texto for ch in claude.chamadas)
        comfy.sem_memoria = False  # o Wedson liberou memória
        c.post(f"/api/etapas/{falha['id']}/rodar")
        esperar(c, video, 7, "esperando_aprovacao")

    assert pedidos_antes == 1
    assert sum(PEDIDO_DO_QUADRO_CHAVE in ch.texto for ch in claude.chamadas) == 1  # o projeto não foi pedido de novo
    assert [ch[0] for ch in comfy.chamadas] == ["liga", "gerar", "desliga"]  # e o desenho saiu desta vez


def test_com_o_roteiro_novo_o_projeto_guardado_nao_vale(tmp_path):
    """O projeto guardado é do roteiro de antes: se o roteiro mudou (ou o quadro-chave foi reprovado com comentário),
    o Claude faz o projeto de novo."""
    from servidor.etapas import PROJETO_SEM_DESENHOS
    projeto = projeto_com({"tipo": "figurinha", "gerar": PIMENTA, "pos": {"x": 540, "y": 900}})
    claude = ClaudeFalso(cenarios=["escreve", "projeto"], projeto=projeto)
    comfy = ComfyUIFalso(sem_memoria=True)
    app, *_ = montar(tmp_path, claude=claude, motores=MotorFalso(), comfyui=comfy)
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Geografia"}).json()
        from tests.servidor.test_fila_e_roteiro import CANAL, criar_video, rodar_roteiro
        canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
        c.put(f"/api/canais/{canal['id']}/tema-do-mapa", json={"tema": "atlas"})
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        c.post(f"/api/etapas/{esperar(c, video, 6, 'esperando_aprovacao')['id']}/aprovar")
        falha = esperar(c, video, 7, "falhou")
        pasta = Path(video["pasta"])
        assert (pasta / PROJETO_SEM_DESENHOS).exists()
        roteiro = pasta / "roteiro.md"
        roteiro.write_text(roteiro.read_text(encoding="utf-8") + "\nUma fala nova no fim.\n", encoding="utf-8")
        comfy.sem_memoria = False
        c.post(f"/api/etapas/{falha['id']}/rodar")
        esperar(c, video, 7, "esperando_aprovacao")

    assert sum(PEDIDO_DO_QUADRO_CHAVE in ch.texto for ch in claude.chamadas) == 2
    assert not (pasta / PROJETO_SEM_DESENHOS).exists()


# ----------------------------------------------------------------- 116i: o desenho de época sem o pedaço solto
class ComPedacoSolto(ComfyUIFalso):
    """O ComfyUI que devolve o desenho com um pedaço solto no canto, como as espadas do Chile (15/11)."""
    def gerar(self, pedido: str, semente: int = 0):
        from PIL import ImageDraw
        self.chamadas.append(("gerar", pedido))
        im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle((40, 20, 110, 140), fill=(150, 150, 150, 255))   # uma espada
        d.rectangle((120, 20, 180, 140), fill=(150, 150, 150, 255))  # a outra, separada: é do assunto
        d.rectangle((10, 170, 22, 190), fill=(150, 150, 150, 255))   # o pedaço de lâmina solto
        return im


def test_no_modo_historia_o_desenho_perde_o_pedaco_solto(tmp_path):
    """15/11, o Chile: as espadas cruzadas vieram do ComfyUI com um pedaço de lâmina solto no canto de baixo."""
    for historia in (True, False):
        pasta = tmp_path / str(historia)
        projeto = projeto_com({"tipo": "figurinha", "gerar": "two crossed swords"})
        figurinhas.preparar(pasta, projeto, ComPedacoSolto(), historia=historia)
        item = figurinhas.ler_registro(pasta)["gerar:two crossed swords"]
        alfa = Image.open(pasta / "figurinhas" / item["arquivo"]).getchannel("A")

        assert alfa.getpixel((75, 80)) == 255 and alfa.getpixel((150, 80)) == 255  # as duas espadas ficam
        assert alfa.getpixel((16, 180)) == (0 if historia else 255)  # o pedaço solto sai (no modo história)



def test_o_desenho_que_anda_e_pedido_de_lado_olhando_para_a_direita(tmp_path):
    """16/11, o vídeo 10: o avião andava de ré. O desenho com "mover" é pedido de lado, olhando para a direita; o motor
    vira o desenho para o lado em que ele anda."""
    comfy = ComfyUIFalso()
    projeto = projeto_com({"tipo": "figurinha", "gerar": "a small passenger airplane", "pos": [-60.0, -1.0],
                           "mover": {"em": ":avião", "para": [-56.0, -0.5]}},
                          {"tipo": "figurinha", "gerar": "a wooden riverboat", "pos": [-60.0, -3.0]})

    figurinhas.preparar(tmp_path, projeto, comfy, historia=True)

    pedidos = [c[1] for c in comfy.chamadas if c[0] == "gerar"]
    assert any("airplane" in p and "facing right" in p for p in pedidos)
    assert any("riverboat" in p and "facing right" not in p for p in pedidos)  # o que fica parado, como foi pedido
