"""Tarefa 67 (11/11, pedido do Wedson: "a gente não tá cuidando muito bem do áudio: música de fundo, efeito de transição...
estão bem repetitivos"). No vídeo 01 do Lupa no Mapa: 118 efeitos em 81 s, 61 whoosh e 39 pop sempre iguais, 33 vezes dois
efeitos colados (aos 16,2 s, cinco whooshes juntos, que somam e estouram) e nenhuma música. Os Shorts do GeoGlobeTales têm
trilha do começo ao fim, uns 25 dB abaixo da voz, sem silêncio nas pausas.

- A música abaixa quando a voz fala e volta nas pausas (em todo canal com música; o Roma em Mapas não tem).
- Os efeitos colados viram um só, o mesmo som não repete em menos de 0,3 s e cada repetição sai num tom um pouco
  diferente. Nasceu no Atlas; em 12/11, a pedido do Wedson ("coloque em todos"), vale também no satélite e no
  pergaminho (o Roma em Mapas)."""
import importlib.util
import json
import math
import struct
import wave

import numpy as np
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_som_do_atlas", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    motor.recorte_do_mundo = lambda lon0, lon1, lat0, lat1: motor.Image.new("RGB", (8, 8))  # a base não importa aqui
    return motor


def gravar(caminho, segundos, partes, taxa=24000):
    """Um WAV mono com tons: partes = [(início, fim, frequência, amplitude)]."""
    amostras = []
    for i in range(int(taxa * segundos)):
        t = i / taxa
        v = sum(a * math.sin(2 * math.pi * f * t) for ini, fim, f, a in partes if ini <= t < fim)
        amostras.append(int(32000 * max(-1.0, min(1.0, v))))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(taxa)
        w.writeframes(struct.pack(f"<{len(amostras)}h", *amostras))


def projeto(tema, elementos, texto="Ele saiu do Chile e foi andando até a casa dele, passo a passo, sem parar nunca."):
    return {"titulo": "Som", "arquivo_saida": "s.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165, "legendas": False,
            "tema": tema, "cenas": [{"id": "S01", "texto": texto, "camera": [-60.0, -20.0, 1.5], "elementos": elementos}]}


def video(m, pasta, proj, teste=True):
    pasta.mkdir(parents=True, exist_ok=True)
    return m.Video(proj, m.Linha(proj, str(pasta), teste=teste))


LINHA = {"tipo": "linha", "pontos": [[-70.0, -50.0], [-60.0, -20.0]], "cor": "#ffd84d", "dur": 1.0}


def tipo(nome):
    """'atlas/clique/03' -> 'clique'; o nome antigo fica como está."""
    return nome.split("/")[1] if nome.startswith("atlas/") else nome


ICONE = {"tipo": "icone", "icone": "skull-crossed-bones", "pos": [-60.0, -20.0]}


def test_no_atlas_os_efeitos_colados_viram_um_so_e_o_mesmo_som_nao_repete_logo(m, tmp_path):
    juntos = [dict(ICONE, em="S01+0.5") for _ in range(5)]  # cinco no mesmo instante, como os whooshes aos 16,2 s do Karl
    seguidos = [dict(ICONE, em=f"S01+{t}") for t in ("2.0", "2.1", "2.25", "2.5")]  # colado (sai), a 0,25 s (sai), a 0,5 s
    elementos = juntos + seguidos

    atlas = video(m, tmp_path / "atlas", projeto("atlas", elementos)).sfx()
    satelite = video(m, tmp_path / "satelite", projeto("satelite", elementos)).sfx()

    assert all(b[0] - a[0] >= 0.12 for a, b in zip(atlas, atlas[1:]))  # nada colado
    assert all(not (tipo(a[1]) == tipo(b[1]) and b[0] - a[0] < 0.3) for a, b in zip(atlas, atlas[1:]))
    assert [round(e[0] - 0.25, 1) for e in atlas] == [0.5, 2.0, 2.5]
    assert satelite == atlas  # 12/11, pedido do Wedson ("em todos"): o Roma em Mapas também


def test_no_atlas_cada_coisa_tem_o_seu_som_na_hora_certa(m, tmp_path):
    """Como no Short do Karl do GeoGlobeTales: o clique no que aparece (ícone, rótulo, título), o boom só no perigo que
    acende em vermelho e no tremor (um a cada 6 s, no máximo), o ding no alfinete com bandeira (até dois, longe um do
    outro) e a linha desenhada em silêncio."""
    texto = " ".join(["palavra"] * 34)  # uma cena de uns 12 s
    elementos = [dict(ICONE, em="S01+0.5"),
                 dict(ICONE, em="S01+2.0", brilho="#ff283c"),
                 dict(LINHA, em="S01+3.0"),
                 {"tipo": "impacto", "em": "S01+3.5"},
                 {"tipo": "rotulo", "texto": "Punta Arenas", "bandeira": "Chile", "pos": [-70.9, -53.2], "em": "S01+5.0"},
                 {"tipo": "rotulo", "texto": "Santiago", "bandeira": "Chile", "pos": [-70.6, -33.4], "em": "S01+6.5"},
                 {"tipo": "titulo", "texto": "1998", "em": "S01+7.5"},
                 {"tipo": "impacto", "em": "S01+9.0"},
                 {"tipo": "pintar", "pais": "Chile", "em": "S01+10.0",
                  "eventos": [{"tipo": "mover", "em": "S01+10.5", "para": [-20.0, 10.0], "dur": 1.2}]}]
    ev = video(m, tmp_path, projeto("atlas", elementos, texto)).sfx()

    assert [(round(e[0] - 0.25, 1), tipo(e[1])) for e in ev] == [
        (0.5, "clique"), (2.0, "boom"), (3.5, "clique"), (5.0, "ding"), (6.5, "clique"), (7.5, "clique"), (9.0, "boom"),
        (10.0, "clique"), (10.5, "whoosh")]  # o país pintado aparece com o clique e, ao mudar de lugar, passa com o whoosh
    assert all(e[1].startswith("atlas/") for e in ev)


def test_no_atlas_o_whoosh_vai_na_viagem_o_riser_no_mergulho_e_o_som_segue_o_lado(m, tmp_path):
    cenas = [{"id": "S01", "texto": "Tudo começou aqui, no meio do continente.", "camera": [-60.0, -20.0, 1.5], "elementos": []},
             {"id": "S02", "texto": "Depois ele seguiu para o leste, perto do mar.", "camera": [-40.0, -15.0, 1.5], "elementos": []},
             {"id": "S03", "texto": "E então chegou bem perto deste ponto aqui.", "camera": [-41.0, -15.5, 4.0], "elementos": []},
             {"id": "S04", "texto": "Por fim voltou para o oeste, para a cordilheira.", "camera": [-70.0, -25.0, 1.5],
              "elementos": []},
             {"id": "S05", "texto": "E ficou ali olhando as montanhas por muito tempo.", "camera": [-70.0, -25.0, 1.65],
              "elementos": []}]  # um ajuste sutil de enquadramento: sem som
    v = video(m, tmp_path, {**projeto("atlas", []), "cenas": cenas})
    ev = v.sfx()
    ini = v.L.inicio

    leste = [e for e in ev if tipo(e[1]) == "whoosh" and abs(e[0] - ini["S02"]) < 0.05]
    oeste = [e for e in ev if tipo(e[1]) == "whoosh" and abs(e[0] - ini["S04"]) < 0.05]
    assert len(leste) == 1 and not leste[0][3]  # a câmera vai para a direita: o som passa da esquerda para a direita
    assert len(oeste) == 1 and oeste[0][3]      # para a esquerda: o som espelhado
    viagem = v.viagens[2]
    riser = [e for e in ev if tipo(e[1]) == "riser"]
    assert len(riser) == 1 and not any(tipo(e[1]) == "whoosh" and abs(e[0] - ini["S03"]) < 0.05 for e in ev)
    assert abs(riser[0][0] + m.duracao_do_som(riser[0][1]) - (ini["S03"] + viagem["dur"])) < 0.05  # acaba na chegada
    assert not any(abs(e[0] - ini["S05"]) < 0.3 for e in ev)  # o reenquadramento sutil (10% de zoom) fica em silêncio


def test_no_atlas_as_versoes_de_cada_som_se_revezam(m, tmp_path):
    elementos = [dict(ICONE, em=f"S01+{0.5 + i:.1f}") for i in range(5)]
    ev = video(m, tmp_path, projeto("atlas", elementos)).sfx()

    assert len({e[1] for e in ev}) >= 4  # cinco cliques, pelo menos quatro arquivos diferentes


def efeitos_do_filtro(m, pasta, tema):
    elementos = [{"tipo": "icone", "icone": "skull-crossed-bones", "pos": [-60.0, -20.0], "em": f"S01+{0.5 + 0.6 * i:.1f}"}
                 for i in range(4)]
    v = video(m, pasta, projeto(tema, elementos))
    saida = pasta / "_render" / "audio_final.wav"
    saida.parent.mkdir(parents=True, exist_ok=True)
    m.montar_audio(m.ffmpeg_bin(), v.proj, str(pasta), v.L, v, str(saida), True)
    return (saida.parent / "audio_filtro.txt").read_text(encoding="utf-8")


def test_no_atlas_cada_repeticao_do_efeito_sai_num_tom_um_pouco_diferente(m, tmp_path):
    import re
    atlas = efeitos_do_filtro(m, tmp_path / "atlas", "atlas")
    satelite = efeitos_do_filtro(m, tmp_path / "satelite", "satelite")

    for filtro in (atlas, satelite):  # 12/11: nos três visuais
        assert len(set(re.findall(r"asetrate=(\d+)", filtro))) >= 3  # quatro cliques, pelo menos três tons


def banda(x, taxa, ini, fim, freq):
    pedaco = x[int(ini * taxa):int(fim * taxa)]
    espectro = np.abs(np.fft.rfft(pedaco * np.hanning(len(pedaco))))
    f = np.fft.rfftfreq(len(pedaco), 1 / taxa)
    return 20 * np.log10(espectro[(f > freq - 150) & (f < freq + 150)].sum() + 1e-9)


def test_a_musica_abaixa_quando_a_voz_fala_e_volta_nas_pausas(m, tmp_path):
    pasta = tmp_path / "trilha"
    gravar(pasta / "audio" / "S01.wav", 4.0, [(0.0, 1.3, 300, 0.5)])  # a voz fala 1,3 s e para
    gravar(pasta / "musica" / "trilha.wav", 8.0, [(0.0, 8.0, 5000, 0.5)])  # a trilha num tom que a voz não tem
    v = video(m, pasta, projeto("atlas", []), teste=False)
    saida = pasta / "_render" / "audio_final.wav"
    saida.parent.mkdir(parents=True, exist_ok=True)

    m.montar_audio(m.ffmpeg_bin(), v.proj, str(pasta), v.L, v, str(saida), False)

    with wave.open(str(saida)) as w:
        taxa, canais = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, canais)[:, 0].astype(float)
    t0 = v.L.inicio["S01"]
    falando = banda(x, taxa, t0 + 0.4, t0 + 1.2, 5000)
    pausa = banda(x, taxa, t0 + 2.3, t0 + 3.3, 5000)
    assert pausa - falando >= 4.0, (falando, pausa)  # a música desce sob a voz e sobe na pausa
    assert pausa > falando - 40  # e não some


def test_o_botao_de_curtir_tem_o_som_dele_no_clique(m, tmp_path):
    """12/11, pedido do Wedson ("evoluir os sons ali, pedindo like"): o pedido de like é o botão na tela, sem fala (a fala
    no meio fazia gente sair, tarefa 46). O clique do CURTIR e o do INSCREVA-SE deixam o tique antigo e ganham o som de
    confirmação, o clique com o ding, cada botão o seu. Com "som": false, o botão continua mudo."""
    texto = " ".join(["palavra"] * 20)
    sons = video(m, tmp_path / "curtir", projeto("satelite", [{"tipo": "curtir", "em": "S01+1.0"}], texto)).sfx()
    mudo = video(m, tmp_path / "mudo", projeto("satelite", [{"tipo": "curtir", "em": "S01+1.0", "som": False}], texto)).sfx()

    assert [tipo(s[1]) for s in sons] == ["clique", "curtir", "clique", "curtir"]  # entra, clica; entra, clica
    assert [s[1] for s in sons if tipo(s[1]) == "curtir"] == ["atlas/curtir/01", "atlas/curtir/02"]
    assert mudo == []


def test_a_musica_fica_no_mesmo_nivel_bem_abaixo_da_voz_seja_a_faixa_alta_ou_baixa(m, tmp_path):
    """12/11, pedido do Wedson: "tem que tomar muito cuidado para essa música não roubar a narração e os efeitos". O volume
    da música era fixo (9% da faixa), e uma faixa gravada alta ficava alta no vídeo. Agora o motor mede a faixa e a põe em
    -30 LUFS antes de ela abaixar sob a voz: com a voz do El Niño (-15 LUFS), a música fica uns 26 dB abaixo dela, um pouco
    abaixo dos ~25 dB dos Shorts do GeoGlobeTales."""
    niveis = {}
    for nome, amplitude in (("alta", 0.9), ("baixa", 0.03)):
        pasta = tmp_path / nome
        gravar(pasta / "audio" / "S01.wav", 4.0, [(0.0, 1.3, 300, 0.5)])  # a voz fala 1,3 s e para
        gravar(pasta / "musica" / "trilha.wav", 8.0, [(0.0, 8.0, 5000, amplitude)])
        v = video(m, pasta, projeto("atlas", []), teste=False)
        saida = pasta / "_render" / "audio_final.wav"
        saida.parent.mkdir(parents=True, exist_ok=True)
        m.montar_audio(m.ffmpeg_bin(), v.proj, str(pasta), v.L, v, str(saida), False)
        with wave.open(str(saida)) as w:
            taxa, canais = w.getframerate(), w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, canais)[:, 0].astype(float)
        t0 = v.L.inicio["S01"]
        niveis[nome] = (banda(x, taxa, t0 + 0.4, t0 + 1.2, 300), banda(x, taxa, t0 + 2.3, t0 + 3.3, 5000))

    (voz, alta), (_voz, baixa) = niveis["alta"], niveis["baixa"]
    assert abs(alta - baixa) < 2.0, niveis  # a faixa alta e a baixa terminam no mesmo nível (antes: 29,5 dB de diferença)
    assert voz - alta >= 12.0, niveis  # e, mesmo na pausa, quando ela sobe, fica bem abaixo da voz
