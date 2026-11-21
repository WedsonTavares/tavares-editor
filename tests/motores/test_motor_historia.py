"""Tarefa 115b, o modo história do Atlas 2.0: o mapa e as letras do Isso Virou História, medidos nos quadros deles
(15/11). Pedido do Wedson: "evoluir o nosso pra ficar praticamente idêntico [...] muito cuidado pra n mexer onde n
precisa". O projeto com "historia": true (o painel só põe no Atlas 2.0 do canal com o modo) sai com:
- o mar azul-marinho puxado para o violeta (o deles: 23, 15, 60) e a terra um pouco mais escura;
- o satélite sem as linhas das fronteiras (só o país pintado tem borda) e o pé da tela escuro;
- o país pintado liso, com a hachura fina na diagonal e a borda creme com um fio escuro por fora;
- a legenda na Alegreya Sans, um pouco mais alta que a nossa (a 65% da tela).
Sem o modo, nada muda (a rede de segurança dos quadros de controle confere o Atlas 2.0 quadro a quadro)."""
import importlib.util

import numpy as np
from PIL import Image
import pytest

from tests.motores.conftest import MOTOR_MAPA, VOZ

pytestmark = pytest.mark.lento

AZUL = "#4a7bd8"


@pytest.fixture(scope="module")
def m():
    spec = importlib.util.spec_from_file_location("motor_historia", MOTOR_MAPA)
    motor = importlib.util.module_from_spec(spec); spec.loader.exec_module(motor)
    return motor


def video(m, tmp_path, historia, tema="atlas2", legendas=False, nome=None):
    p = {"titulo": "Modo história", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": legendas, "tema": tema, "cenas": [
             {"id": "S01", "texto": "A Bolívia fica no meio da América do Sul, longe do mar.", "camera": [-64.8, -17.0, 1.2],
              "elementos": [{"tipo": "pintar", "paises": ["Bolívia"], "cor": AZUL, "em": "S01", "fica": True,
                             "rotulo": False}]}]}
    if historia:
        p["historia"] = True
    pasta = tmp_path / (nome or f"{tema}_{historia}_{legendas}")
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def no_ponto(m, v, im, lon, lat, raio=6):
    """A cor média em volta do ponto do mapa, na tela."""
    cx = v.mapa.caixa(v.camera(2.0))
    x, y = (int(c) for c in v.mapa.para_tela(cx, lon, lat))
    a = np.asarray(im.convert("RGB"), dtype=float)[y - raio:y + raio, x - raio:x + raio]
    return a.reshape(-1, 3).mean(0)


def test_o_mar_fica_azul_marinho_e_a_terra_mais_escura(m, tmp_path):
    sem, com = video(m, tmp_path, False), video(m, tmp_path, True)
    a, b = sem.quadro(2.0), com.quadro(2.0)

    mar_antes, mar = no_ponto(m, sem, a, -78.0, -12.0), no_ponto(m, com, b, -78.0, -12.0)
    assert mar_antes[1] > mar_antes[0] + 15  # o nosso: azul puxado para o verde
    assert mar[0] >= mar[1] and mar[2] > mar[0] + 20 and mar[2] < 90  # o deles: marinho, puxado para o violeta
    terra_antes, terra = no_ponto(m, sem, a, -55.0, -12.0), no_ponto(m, com, b, -55.0, -12.0)
    assert terra.sum() < 0.92 * terra_antes.sum()


def test_o_satelite_fica_sem_as_linhas_das_fronteiras(m, tmp_path):
    """A fronteira do Brasil com o Peru, longe da tinta: no nosso, a linha branca; no deles, o satélite liso."""
    sem, com = video(m, tmp_path, False), video(m, tmp_path, True)

    def claros(v):
        im = v.quadro(2.0)
        cx = v.mapa.caixa(v.camera(2.0))
        x, y = (int(c) for c in v.mapa.para_tela(cx, -70.6, -9.6))  # a linha reta do Acre
        a = np.asarray(im.convert("RGB"), dtype=float)[y - 25:y + 25, x - 25:x + 25]
        return int((a.min(axis=2) > 150).sum())

    assert claros(sem) > 15 and claros(com) == 0


def test_o_pe_da_tela_escurece(m, tmp_path):
    sem, com = video(m, tmp_path, False), video(m, tmp_path, True)
    a = np.asarray(sem.quadro(2.0).convert("L"), dtype=float)
    b = np.asarray(com.quadro(2.0).convert("L"), dtype=float)
    pe, meio = slice(int(m.H * 0.88), m.H), slice(int(m.H * 0.40), int(m.H * 0.50))

    assert b[pe].mean() / b[meio].mean() < 0.75 * (a[pe].mean() / a[meio].mean())


def test_o_pais_pintado_tem_a_hachura_e_a_borda_creme(m, tmp_path):
    sem, com = video(m, tmp_path, False), video(m, tmp_path, True)
    a, b = sem.quadro(2.0), com.quadro(2.0)

    def dentro(v, im):  # um pedaço da Bolívia longe da borda
        cx = v.mapa.caixa(v.camera(2.0))
        x, y = (int(c) for c in v.mapa.para_tela(cx, -64.0, -15.5))
        return np.asarray(im.convert("L"), dtype=float)[y - 30:y + 30, x - 30:x + 30]

    listras = dentro(com, b)
    assert listras.std() > 2.0 * dentro(sem, a).std()  # as listras, um tom mais claro
    diag = [listras[i, i] for i in range(60)]  # na diagonal "\", a hachura "/" alterna claro e escuro
    anti = [listras[i, 59 - i] for i in range(60)]  # ao longo da listra, o tom quase não muda
    assert np.std(diag) > 2.0 * np.std(anti)

    rgb = np.asarray(b.convert("RGB"), dtype=int)
    cx = com.mapa.caixa(com.camera(2.0))
    x, y = (int(c) for c in com.mapa.para_tela(cx, -64.8, -17.0))
    linha = rgb[y, x:]  # do meio da Bolívia para a direita: a borda creme e, logo depois, o fio escuro
    i = next(i for i, p in enumerate(linha) if p.min() > 215)
    assert linha[i][0] >= linha[i][2] - 12  # creme ou branco (não o azul claro)
    fio = min(int(p.sum()) for p in linha[i:i + 12])
    terra = np.mean([int(p.sum()) for p in linha[i + 20:i + 40]])
    assert fio < 0.7 * terra  # o fio escuro por fora da borda, mais escuro que a terra em volta


def test_a_legenda_vem_na_letra_deles_e_mais_alta(m, tmp_path):
    sem, com = video(m, tmp_path, False, legendas=True), video(m, tmp_path, True, legendas=True)
    t = sem.L.palavras["S01"][1][1] + 0.05  # a segunda palavra, em amarelo

    def amarelo(v):
        a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)
        ys, _ = np.nonzero((a[..., 0] > 220) & (a[..., 1] > 180) & (a[..., 2] < 120))
        return ys.mean()

    assert abs(amarelo(sem) - 1365) < 40
    assert abs(amarelo(com) - 1320) < 40  # 116c: a 69% da tela (a deles fica a 65%; no nosso, cobria o meio do mapa)
    assert "Alegreya" in m.ARQUIVOS_DAS_FONTES["texto"]
    video(m, tmp_path, False, nome="de_volta")  # o vídeo seguinte, sem o modo, volta para as letras de antes
    assert "Montserrat" in m.ARQUIVOS_DAS_FONTES["texto"]


def test_o_modo_so_vale_no_atlas_2(m, tmp_path):
    assert video(m, tmp_path, True).historia is True
    assert video(m, tmp_path, True, tema="atlas").historia is False
    assert video(m, tmp_path, False).historia is False


# ----------------------------------------------------------------- 115c: o gancho
def video_com_titulo(m, tmp_path, historia):
    texto = "Por que a Espanha não entrou na Segunda Guerra? Hitler queria muito a Espanha do lado dele."
    p = {"titulo": "Espanha", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": True, "tema": "atlas2", "cenas": [
             {"id": "S01", "texto": texto, "camera": [-4.0, 44.0, 1.4], "elementos": [
                 {"tipo": "pintar", "paises": ["Espanha"], "cor": "#4a7bd8", "em": "S01", "fica": True, "rotulo": False},
                 {"tipo": "titulo", "texto": "Por que a Espanha\nnão entrou na Segunda Guerra?", "em": "S01",
                  "ate": ":hitler", "destaque": ["Espanha"]}]}]}
    if historia:
        p["historia"] = True
    pasta = tmp_path / f"titulo_{historia}"
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def test_o_titulo_vem_em_duas_linhas_com_a_palavra_chave_dourada(m, tmp_path):
    v = video_com_titulo(m, tmp_path, True)
    falas = v.L.palavras["S01"]
    t = falas[8][1] + 0.4  # "guerra?" já dita
    a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)

    alto = a[int(m.H * 0.10):int(m.H * 0.17)]  # a primeira linha, perto de 270 px
    dourado = (alto[..., 0] > 225) & (alto[..., 1] > 180) & (alto[..., 2] < 185) & (alto[..., 0] - alto[..., 2] > 45)
    branco = alto.min(axis=2) > 235
    assert dourado.sum() > 1500 and branco.sum() > 1500  # "POR QUE A" em branco, "ESPANHA" em dourado
    _, xs = np.nonzero(dourado)
    _, xb = np.nonzero(branco)
    assert xs.mean() > xb.mean()  # a palavra-chave no fim da linha
    vermelho = (alto[..., 0] > 170) & (alto[..., 1] < 90) & (alto[..., 2] < 90)
    assert vermelho.sum() < 50  # sem a bandeira dentro das letras (o título do Atlas 2.0 de sempre)
    ys, _ = np.nonzero(dourado)
    cima, baixo_ = alto[ys[ys < np.median(ys)], xs[ys < np.median(ys)]], alto[ys[ys > np.median(ys)], xs[ys > np.median(ys)]]
    assert cima[:, 2].mean() > baixo_[:, 2].mean() + 15  # o degradê: mais claro em cima, mais dourado embaixo

    def altura_das_letras(faixa):
        linhas = np.nonzero((faixa.min(axis=2) > 225).sum(axis=1) > 3)[0]
        return linhas.max() - linhas.min()

    baixo = a[int(m.H * 0.175):int(m.H * 0.235)]  # a segunda linha, perto de 385 px, menor
    assert (baixo.min(axis=2) > 225).sum() > 800
    assert altura_das_letras(baixo) < 0.8 * altura_das_letras(alto)


def test_o_titulo_entra_palavra_por_palavra_com_a_voz(m, tmp_path):
    v = video_com_titulo(m, tmp_path, True)
    falas = v.L.palavras["S01"]

    def claros(t):
        a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)[int(m.H * 0.10):int(m.H * 0.23)]
        return int((a.min(axis=2) > 225).sum())

    antes, meio, fim = claros(falas[1][1] + 0.25), claros(falas[3][1] + 0.25), claros(falas[8][1] + 0.4)
    assert antes < meio < fim


def test_a_legenda_nao_repete_o_titulo(m, tmp_path):
    v = video_com_titulo(m, tmp_path, True)
    falas = v.L.palavras["S01"]

    def legenda(t):
        a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)[int(m.H * 0.60):int(m.H * 0.70)]
        return int(((a[..., 0] > 220) & (a[..., 1] > 190) & (a[..., 2] < 120)).sum())  # a palavra da vez, amarela

    assert legenda(falas[3][1] + 0.1) == 0  # "Espanha", no título: a legenda espera
    assert legenda(falas[10][1] + 0.1) > 200  # "queria", depois do título: a legenda volta


# ----------------------------------------------------------------- 115d: a linha do tempo
def video_com_ano(m, tmp_path):
    p = {"titulo": "Prússia", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2", "historia": True, "cenas": [
             {"id": "S01", "texto": "Em 1740, o rei soldado tinha um exército enorme para um país tão pequeno.",
              "camera": [16.0, 53.0, 1.5], "elementos": [
                  {"tipo": "ano", "ano": "1740", "nome": "O rei soldado", "em": "S01"}]},
             {"id": "S02", "texto": "Dois anos depois, o filho dele tomou a Silésia da Áustria.",
              "camera": [16.0, 53.0, 1.5], "elementos": [
                  {"tipo": "ano", "ano": "1742", "nome": "Frederico, o Grande", "em": "S02"}]}]}
    pasta = tmp_path / "ano"
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def ampulheta_e_ano(a):
    """(pixels de madeira, de areia, do ano creme) na faixa do alto da tela, e a coluna do meio do ano."""
    faixa = a[150:350]
    madeira = (faixa[..., 0] > 80) & (faixa[..., 0] < 200) & (faixa[..., 2] < 90) & (faixa[..., 0] - faixa[..., 2] > 45)         & (faixa[..., 1] < faixa[..., 0] - 15)
    areia = (faixa[..., 0] > 190) & (faixa[..., 1] > 140) & (faixa[..., 2] < 120)
    creme = (faixa[..., 0] > 235) & (faixa[..., 1] > 228) & (faixa[..., 2] > 190)
    return madeira, areia, creme


def test_o_ano_vem_com_a_ampulheta_e_o_nome(m, tmp_path):
    """116d (15/11, a escolha do Wedson): no lugar da régua, a ampulheta de época ao lado do ano serifado, com o nome do
    momento embaixo."""
    v = video_com_ano(m, tmp_path)
    a = np.asarray(v.quadro(v.L.inicio["S01"] + 1.5).convert("RGB"), dtype=int)
    madeira, areia, creme = ampulheta_e_ano(a)

    assert madeira.sum() > 150 and areia.sum() > 60  # a ampulheta
    _, xm = np.nonzero(madeira)
    ys, xs = np.nonzero(creme[:130])  # o ano
    assert len(ys) > 1500 and xm.mean() < xs.min()  # a ampulheta à esquerda do ano
    assert abs((xm.min() + xs.max()) / 2 - m.W / 2) < 40  # o conjunto no meio da tela
    nome = creme[150:200]
    assert nome.sum() > 300  # o nome do momento embaixo


def test_a_ampulheta_e_30_por_cento_menor_que_a_primeira(m, tmp_path):
    """15/11, o Chile refeito: "a ampulheta, ela tá muito grande. Se puder dar uma diminuída dela uns 30%". A primeira
    tinha 1,05 vez o tamanho da letra do ano (115 px no ano de 110)."""
    v = video_com_ano(m, tmp_path)
    madeira, _, _ = ampulheta_e_ano(np.asarray(v.quadro(v.L.inicio["S01"] + 1.5).convert("RGB"), dtype=int))
    ys, _ = np.nonzero(madeira)

    assert 0.6 * 115 < ys.max() - ys.min() < 0.8 * 115


def test_a_areia_escorre_enquanto_o_momento_dura(m, tmp_path):
    v = video_com_ano(m, tmp_path)

    def areia_em_cima(t):
        a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)
        madeira, areia, _ = ampulheta_e_ano(a)
        ys, _ = np.nonzero(madeira)
        meio = (ys.min() + ys.max()) / 2
        yr, _ = np.nonzero(areia)
        return int((yr < meio).sum())

    comeco, fim = areia_em_cima(v.L.inicio["S01"] + 1.0), areia_em_cima(v.L.inicio["S02"] - 0.2)
    assert comeco > fim + 20


def test_o_ano_novo_entra_no_lugar_sem_sobrepor(m, tmp_path):
    """No Chile, a troca de "Século XV" para "1541" mostrou os dois anos um por cima do outro ("Sé1541XV")."""
    v = video_com_ano(m, tmp_path)
    t = v.L.inicio["S02"] + 0.6
    a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)
    p = dict(v.proj); p["cenas"] = [dict(p["cenas"][0], elementos=[]), p["cenas"][1]]
    (tmp_path / "so_o_novo").mkdir()
    b = np.asarray(m.Video(p, m.Linha(p, str(tmp_path / "so_o_novo"), teste=True)).quadro(t).convert("RGB"), dtype=int)

    assert np.abs(a[150:350] - b[150:350]).mean() < 1.0  # só o ano novo, igual ao vídeo que só tem ele


def test_o_ano_nao_borra_quando_a_camera_anda(m, tmp_path, monkeypatch):
    """No Chile, na viagem da câmera, o borrão do movimento passava por cima do ano."""
    v = video_com_ano(m, tmp_path)
    monkeypatch.setattr(m, "desfoque_de_zoom", lambda q, forca: Image.new("RGBA", q.size, (0, 0, 0, 255)))
    a = np.asarray(v.quadro(v.L.inicio["S01"] + 1.5).convert("RGB"), dtype=int)
    _, _, creme = ampulheta_e_ano(a)

    assert creme.sum() > 1500  # o ano vem depois do borrão


# ----------------------------------------------------------------- 115e: as fotos de época
MARROM, AZUL_DA_FOTO = (120, 84, 46), (40, 90, 200)


def video_com_retratos(m, tmp_path, elementos):
    import json
    from PIL import Image, ImageDraw
    pasta = tmp_path / "retratos"
    (pasta / "figurinhas").mkdir(parents=True)
    original = Image.new("RGB", (800, 1000), MARROM)
    ImageDraw.Draw(original).ellipse((250, 250, 550, 750), fill=AZUL_DA_FOTO)
    original.save(pasta / "figurinhas" / "rei.jpg", quality=95)
    original.convert("RGBA").save(pasta / "figurinhas" / "rei.png")
    (pasta / "figurinhas" / "registro.json").write_text(json.dumps(
        {"Rei.jpg": {"arquivo": "rei.png", "original": "rei.jpg"}}), encoding="utf-8")
    p = {"titulo": "Retratos", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2", "historia": True, "cenas": [
             {"id": "S01", "texto": "Em 1701, o príncipe se coroou rei em Königsberg, longe de Berlim.",
              "camera": [16.0, 53.0, 1.5], "elementos": elementos}]}
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def test_o_retrato_de_epoca_vem_na_moldura_dourada(m, tmp_path):
    v = video_com_retratos(m, tmp_path, [{"tipo": "retrato", "imagem": "Rei.jpg", "forma": "quadro", "tam": 300,
                                          "pos": {"x": 300, "y": 700}, "em": "S01"}])
    a = np.asarray(v.quadro(v.L.inicio["S01"] + 1.5).convert("RGB"), dtype=int)

    caixa = a[480:920, 130:470]
    ouro = (caixa[..., 0] > 170) & (caixa[..., 1] > 120) & (caixa[..., 2] < 120) & (caixa[..., 0] - caixa[..., 2] > 70)
    assert ouro.sum() > 4000  # a moldura
    assert np.abs(a[700, 300] - np.array(AZUL_DA_FOTO)).sum() < 60  # a pintura por dentro
    altura = np.nonzero(ouro.sum(axis=1) > 20)[0]
    largura = np.nonzero(ouro.sum(axis=0) > 20)[0]
    assert (altura.max() - altura.min()) > 1.15 * (largura.max() - largura.min())  # o quadro em pé


def test_o_alfinete_e_a_foto_redonda_com_o_aro_da_cor_e_a_ponta(m, tmp_path):
    v = video_com_retratos(m, tmp_path, [{"tipo": "retrato", "imagem": "Rei.jpg", "pos": [20.5, 54.7], "tam": 130,
                                          "borda": "#c8283f", "em": "S01"}])
    t = v.L.inicio["S01"] + 1.5
    a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)
    cx = v.mapa.caixa(v.camera(t))
    x, y = (int(c) for c in v.mapa.para_tela(cx, 20.5, 54.7))

    acima = a[y - 200:y, x - 90:x + 90]
    vermelho = (acima[..., 0] > 160) & (acima[..., 1] < 80) & (acima[..., 2] < 100)
    assert vermelho.sum() > 600  # o aro na cor pedida, acima do ponto (o alfinete fica em pé no lugar)
    ys, _ = np.nonzero(vermelho)
    assert ys.mean() < 150  # a foto fica acima da ponta
    ponta = a[y - 14:y - 2, x - 3:x + 4]
    assert ponta.min(axis=2).mean() > 170  # a ponta clara encostando no lugar


# ----------------------------------------------------------------- 115f: os desenhos de época
def video_com_desenhos(m, tmp_path, elementos, nome="desenhos"):
    import json
    from PIL import Image, ImageDraw
    pasta = tmp_path / nome
    (pasta / "figurinhas").mkdir(parents=True)
    soldado = Image.new("RGBA", (300, 600), (0, 0, 0, 0))
    ImageDraw.Draw(soldado).rectangle((100, 60, 200, 560), fill=AZUL_DA_FOTO + (255,))
    soldado.save(pasta / "figurinhas" / "soldado.png")
    (pasta / "figurinhas" / "registro.json").write_text(json.dumps(
        {"gerar:a prussian grenadier": {"arquivo": "soldado.png"}}), encoding="utf-8")
    p = {"titulo": "Desenhos", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2", "historia": True, "cenas": [
             {"id": "S01", "texto": "Os reis prussianos criaram um exército gigante, e em 1947 os aliados aboliram a Prússia.",
              "camera": [16.0, 53.0, 1.5], "elementos": elementos}]}
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def test_o_documento_de_epoca_e_uma_folha_de_papel_antigo(m, tmp_path):
    v = video_com_desenhos(m, tmp_path, [{"tipo": "documento", "cabecalho": "Conselho de Controle Aliado",
                                          "titulo": "Lei nº 46", "subtitulo": "Abolição do Estado da Prússia",
                                          "data": "Berlim, 25 de fevereiro de 1947", "pos": {"x": 300, "y": 700},
                                          "em": "S01"}])
    a = np.asarray(v.quadro(v.L.inicio["S01"] + 1.5).convert("RGB"), dtype=int)

    folha = a[500:900, 150:450]
    papel = (folha[..., 0] > 195) & (folha[..., 1] > 185) & (folha[..., 2] > 150) & (folha[..., 0] - folha[..., 2] > 12)
    assert papel.mean() > 0.55  # o papel creme
    tinta = folha.max(axis=2) < 90
    assert tinta.sum() > 1500  # o título e as linhas escritas em tinta escura


def test_o_desenho_de_epoca_nao_tem_o_contorno_branco_de_figurinha(m, tmp_path):
    v = video_com_desenhos(m, tmp_path, [{"tipo": "figurinha", "gerar": "a prussian grenadier", "tam": 400,
                                          "pos": {"x": 540, "y": 1000}, "em": "S01"}])
    a = np.asarray(v.quadro(v.L.inicio["S01"] + 1.5).convert("RGB"), dtype=int)

    perto = a[780:1220, 380:700]
    azul = (perto[..., 2] > 160) & (perto[..., 0] < 90)
    assert azul.sum() > 3000
    branco = perto.min(axis=2) > 225
    assert branco.sum() < 200  # sem o adesivo branco em volta


def test_a_fila_de_soldados_marcha(m, tmp_path):
    v = video_com_desenhos(m, tmp_path, [{"tipo": "figurinha", "gerar": "a prussian grenadier", "tam": 260, "fila": 5,
                                          "pos": {"x": 540, "y": 1050}, "em": "S01"}])

    def soldados(t):
        faixa = np.asarray(v.quadro(t).convert("RGB"), dtype=int)[1000:1100]
        coluna = ((faixa[..., 2] > 160) & (faixa[..., 0] < 90)).any(axis=0)
        inicios = np.nonzero(coluna[1:] & ~coluna[:-1])[0]
        return len(inicios) + int(coluna[0]), np.nonzero(coluna)[0].mean()

    n, x0 = soldados(v.L.inicio["S01"] + 1.0)
    _, x1 = soldados(v.L.inicio["S01"] + 2.0)
    assert n >= 4  # a fila
    assert abs(x1 - x0) > 15  # andando


def test_o_anel_de_foco_escurece_em_volta(m, tmp_path):
    v = video_com_desenhos(m, tmp_path, [{"tipo": "anel", "pos": [20.5, 54.7], "foco": True, "raio": 120, "em": "S01"}])
    sem = video_com_desenhos(m, tmp_path, [], nome="sem")
    t = v.L.inicio["S01"] + 1.5
    a = np.asarray(v.quadro(t).convert("L"), dtype=float)
    b = np.asarray(sem.quadro(t).convert("L"), dtype=float)
    cx = v.mapa.caixa(v.camera(t))
    x, y = (int(c) for c in v.mapa.para_tela(cx, 20.5, 54.7))

    dentro = (slice(y - 60, y + 60), slice(x - 60, x + 60))
    assert abs(a[dentro].mean() - b[dentro].mean()) < 3  # por dentro, o mapa como é
    fora = (slice(y - 400, y - 250), slice(max(0, x - 400), x - 250))
    assert a[fora].mean() < 0.8 * b[fora].mean()  # em volta, mais escuro
    anel = a[y - 125:y - 115, x - 5:x + 5]
    assert anel.mean() > b[y - 125:y - 115, x - 5:x + 5].mean() + 40  # o aro claro


# ----------------------------------------------------------------- a conferência da demonstração (15/11)
def test_de_perto_o_pais_continua_pintado(m, tmp_path):
    """No Atlas 2.0, de perto, a tinta some e o satélite aparece por dentro (tarefa 94); no deles, o país continua pintado."""
    p = {"titulo": "Perto", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165, "legendas": False,
         "tema": "atlas2", "historia": True, "cenas": [
             {"id": "S01", "texto": "Com ela, tomaria Gibraltar e fecharia o Mediterrâneo aos britânicos.",
              "camera": [-4.6, 37.6, 3.4], "elementos": [
                  {"tipo": "pintar", "paises": ["Espanha"], "cor": "#e8b92e", "em": "S01", "fica": True, "rotulo": False}]}]}
    pasta = tmp_path / "perto"; pasta.mkdir()
    v = m.Video(p, m.Linha(p, str(pasta), teste=True))
    t = 1.5
    a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)
    cx = v.mapa.caixa(v.camera(t))
    x, y = (int(c) for c in v.mapa.para_tela(cx, -4.0, 38.5))  # dentro da Espanha, perto de Córdoba

    assert np.abs(a[y - 10:y + 10, x - 10:x + 10].reshape(-1, 3).mean(0) - np.array([232, 185, 46])).sum() < 70


def test_o_titulo_comprido_do_documento_cabe_na_folha(m, tmp_path):
    v = video_com_desenhos(m, tmp_path, [{"tipo": "documento", "titulo": "Ordem reservada do Estado-Maior", "giro": 0,
                                          "pos": {"x": 540, "y": 900}, "em": "S01"}])
    doc = next(e for e in v.elems if e.s["tipo"] == "documento")
    a = np.asarray(doc.imagem().convert("RGBA"), dtype=int)
    papel = a[..., 3] > 250
    ys, xs = np.nonzero(papel)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    faixa = a[y0 + int((y1 - y0) * 0.05):y0 + int((y1 - y0) * 0.3)]
    tinta = (faixa[..., :3].max(axis=2) < 90) & (faixa[..., 3] > 250)
    _, xt = np.nonzero(tinta)

    assert xt.min() > x0 + (x1 - x0) * 0.04 and xt.max() < x1 - (x1 - x0) * 0.04  # a margem do papel fica livre


# ----------------------------------------------------------------- 115i: os sons do modo história
def video_com_sons(m, tmp_path, historia):
    """Um Short com o que dá som no Atlas 2.0: o país pintado, o rótulo, o contador, a fila de soldados, o documento, as
    moedas, o carimbo e duas viagens da câmera."""
    elementos = [
        {"tipo": "pintar", "paises": ["Espanha"], "cor": "#e8b92e", "em": "S01", "fica": True},
        {"tipo": "rotulo", "texto": "Madri", "pos": [-3.7, 40.4], "em": "S01"},
        {"tipo": "contador", "valor": 100000, "legenda": "toneladas de grãos", "em": "S01"},
        {"tipo": "figurinha", "gerar": "a prussian grenadier", "fila": 5, "pos": {"x": 540, "y": 1100}, "em": "S01"}]
    v = video_com_desenhos(m, tmp_path, elementos, nome=f"sons_{historia}")
    p = dict(v.proj)
    p["cenas"] = [dict(p["cenas"][0], elementos=elementos),
                  {"id": "S02", "texto": "Franco cobrou caro: grãos, combustível e armas.", "camera": [-3.5, 40.0, 2.4],
                   "elementos": [{"tipo": "figurinha", "gerar": "a prussian grenadier", "som": "moedas",
                                  "pos": {"x": 540, "y": 900}, "em": "S02"},
                                 {"tipo": "documento", "titulo": "Lei nº 46", "pos": {"x": 300, "y": 760},
                                  "em": "S02:combustível"}]},
                  {"id": "S03", "texto": "Mas Hitler não aceitou o preço.", "camera": [10.0, 51.0, 1.4],
                   "elementos": [{"tipo": "carimbo", "texto": "RECUSADO", "em": "S03"}]}]
    if not historia:
        p.pop("historia", None)
    return m.Video(p, m.Linha(p, v.L.pasta, teste=True))


def sons(v):
    return [s[1] for s in v.sfx()]


def test_o_modo_historia_tira_o_clique_de_cada_coisa_e_o_ding(m, tmp_path):
    """Medido nos Shorts deles (a voz separada pelo Demucs): de 2 a 16 efeitos no vídeo inteiro, nos momentos grandes;
    o Atlas 2.0 põe uns 35 por minuto (o clique em tudo o que entra)."""
    sem, com = video_com_sons(m, tmp_path, False), video_com_sons(m, tmp_path, True)

    assert any("/clique/" in s for s in sons(sem))
    assert not any("/clique/" in s or "/ding/" in s for s in sons(com))
    assert len(sons(com)) < len(sons(sem))


def test_a_coisa_que_entra_tem_o_som_dela(m, tmp_path):
    """As moedas que aparecem tilintam, a fila marcha, o documento faz o barulho do papel; o impacto continua o boom."""
    com = sons(video_com_sons(m, tmp_path, True))

    for som in ("/moedas/", "/marcha/", "/papel/", "/boom/"):
        assert any(som in s for s in com), (som, com)


def test_o_som_de_epoca_so_vale_no_modo(m, tmp_path):
    sem = sons(video_com_sons(m, tmp_path, False))

    assert not any(s for s in sem if any(x in s for x in ("/moedas/", "/marcha/", "/papel/", "/espada/")))


# ----------------------------------------------------------------- 115k: a câmera que aproxima devagar
def video_de_tomadas(m, tmp_path, historia):
    """Três cenas no mesmo enquadramento (uma tomada) e uma quarta em outro lugar."""
    cenas = [{"id": "S01", "texto": "Em 1940, a França caiu, e Hitler olhou para o sul.", "camera": [-3.5, 40.0, 1.9]},
             {"id": "S02", "texto": "Franco se ofereceu para entrar na guerra.", "elementos": []},
             {"id": "S03", "texto": "Mas cobrou um preço alto pelo apoio.", "elementos": []},
             {"id": "S04", "texto": "Em Berlim, ninguém gostou da conta.", "camera": [13.4, 52.5, 2.2], "elementos": []}]
    for c in cenas:
        c.setdefault("elementos", [])
    p = {"titulo": "Tomadas", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2", "cenas": cenas}
    if historia:
        p.update(historia=True, aproximacao=m.APROXIMACAO_MEDIDA)
    pasta = tmp_path / f"tomadas_{historia}"
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def test_a_camera_aproxima_devagar_e_nao_volta_entre_as_cenas(m, tmp_path):
    """Medido nos 7 Shorts deles: a câmera aproxima devagar (uns 2% de zoom por segundo) em boa parte do tempo, e quase
    não corta. A aproximação é da tomada inteira (as cenas seguidas no mesmo lugar): o empurrão antigo, cena a cena,
    voltava para trás no começo de cada cena (o vai e vem que a demonstração de 15/11 mostrou)."""
    v = video_de_tomadas(m, tmp_path, True)
    fim = v.L.inicio["S04"] - 0.05
    tempos = [i * 0.05 for i in range(int(fim / 0.05))]
    zooms = [v.camera(t)[2] for t in tempos]

    assert all(b >= a - 1e-9 for a, b in zip(zooms, zooms[1:]))  # nunca volta
    assert zooms[-1] / zooms[0] > 1 + 0.008 * fim  # aproximou de verdade (perto de 1,2% por segundo)
    assert max(b / a for a, b in zip(zooms, zooms[1:])) < 1.002  # devagar, sem salto


def test_sem_o_modo_a_camera_do_atlas_2_fica_parada(m, tmp_path):
    assert m.APROXIMACAO_DA_HISTORIA == 0.0  # desligada até o Wedson aprovar a comparação (15/11)
    v = video_de_tomadas(m, tmp_path, False)
    zooms = {round(v.camera(t)[2], 6) for t in (0.5, 2.0, 4.0, v.L.inicio["S03"] + 0.5)}

    assert len(zooms) == 1


def projeto_do_japao(m, tmp_path, cenas, nome):
    for c in cenas:
        c.setdefault("elementos", [])
    p = {"titulo": "Soja", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2", "cenas": cenas, "historia": True, "aproximacao": m.APROXIMACAO_MEDIDA}
    pasta = tmp_path / nome
    pasta.mkdir()
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def test_a_viagem_longa_numa_cena_curta_vai_pelo_globo(m, tmp_path):
    """18/11, o vídeo 17 do Lupa no Mapa (a soja): dos EUA ao Japão, a câmera pousava na cena "O Japão.", de 1,4 s. O globo
    pedia mais de 2 s de cena, e a câmera atravessou o mundo pelo mapa plano em 1 s (o Wedson: "não deu aquele zoom para
    trás para ver o globo inteiro"). O tempo da viagem conta o lugar inteiro, até a próxima troca de câmera."""
    v = projeto_do_japao(m, tmp_path, [
        {"id": "S01", "texto": "Os Estados Unidos proibiram vender soja para fora.", "camera": [-100.0, 40.0, 1.0]},
        {"id": "S02", "texto": "O Japão.", "camera": [138.0, 37.0, 2.2]},
        {"id": "S03", "texto": "Comprava deles quase toda a soja do shoyu e do tofu."}], "japao")

    assert "S02" in v.globos and 1 not in v.viagens  # pelo globo, e não pelo mapa plano
    assert v.globos["S02"]["dur"] > 2.0  # o tempo da distância de verdade, e não o da cena curta


def test_o_contador_chega_no_numero_quando_a_voz_fala_o_numero(m, tmp_path):
    """18/11, o vídeo 17: a voz dizia "cento e oitenta milhões" e a tela ainda mostrava 62 milhões; o contador começava a
    contar na palavra e chegava ao número depois que a voz já tinha passado. Agora ele conta antes e chega ao número
    quando a palavra termina."""
    v = projeto_do_japao(m, tmp_path, [
        {"id": "S01", "texto": "Hoje, o Brasil colhe 180 milhões de toneladas de soja.",
         "fala": "Hoje, o Brasil colhe cento e oitenta milhões de toneladas de soja.", "camera": [-54.0, -14.0, 1.0],
         "elementos": [{"tipo": "contador", "em": ":180", "valor": 180, "legenda": "milhões de toneladas"}]}], "contador")

    contador = next(e for e in v.elems if isinstance(e, m.Contador))
    _w, inicio, fim = next(p for p in v.L.palavras["S01"] if p[0].startswith("180"))
    assert contador.valor_em(fim) == 180  # chegou quando a voz terminou o número
    assert contador.valor_em(inicio) > 0  # e já estava contando quando ele começou
    assert contador.t0 >= v.L.inicio["S01"]


def test_o_globo_no_meio_do_video_sai_de_onde_a_aproximacao_parou(m, tmp_path):
    """17/11, o vídeo 16 do Lupa no Mapa (a Groenlândia): a cena do meio com "globo": {} (sem "de") derrubava o
    quadro-chave ('Video' object has no attribute 'partida'). A saída do globo contava a aproximação da cena anterior
    antes de o motor montar as tomadas; agora ela entra depois, com as tomadas prontas."""
    cenas = [{"id": "S01", "texto": "Em 1940, a França caiu, e Hitler olhou para o sul.", "camera": [-3.5, 40.0, 1.9]},
             {"id": "S02", "texto": "Franco se ofereceu para entrar na guerra.", "elementos": []},
             {"id": "S03", "texto": "Do outro lado do oceano, Washington só olhava.", "camera": [-77.0, 38.9, 1.6],
              "globo": {}, "elementos": []}]
    for c in cenas:
        c.setdefault("elementos", [])
    p = {"titulo": "Globo no meio", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2", "cenas": cenas, "historia": True, "aproximacao": m.APROXIMACAO_MEDIDA}
    pasta = tmp_path / "globo_no_meio"
    pasta.mkdir()

    v = m.Video(p, m.Linha(p, str(pasta), teste=True))

    g = v.globos["S03"]
    aproximou = v.aproximacao(1, g["t0"])
    assert g["plano"] and aproximou > 1.0  # a câmera da tomada de S01 e S02 já tinha aproximado
    assert g["origem"][2] == pytest.approx(v.cams[1][2] * (1 + v.empurrao) * aproximou)
    v.quadro(g["t0"] + 0.3)  # o globo gira sem erro


def test_a_viagem_sai_de_onde_a_aproximacao_parou(m, tmp_path):
    v = video_de_tomadas(m, tmp_path, True)
    passos = [v.camera(v.L.inicio["S04"] - 0.6 + i / 60)[2] for i in range(120)]

    assert max(abs(b / a - 1) for a, b in zip(passos, passos[1:])) < 0.03  # a viagem começa sem pulo de zoom


# ----------------------------------------------------------------- 116a: as pausas da fala
def linha_de(m, tmp_path, historia, pausas=None):
    falas = ["Em mil oitocentos e dezoito,", "o Chile declarou a independência.", "Mas na prática era pouco.",
             "Então, para onde crescer?", "Para o sul."]
    cenas = [{"id": f"S{i + 1:02d}", "texto": f, "camera": [-70.0, -30.0, 1.4], "elementos": []} for i, f in enumerate(falas)]
    for i, pausa in (pausas or {}).items():
        cenas[i]["pausa_depois"] = pausa
    p = {"titulo": "Pausas", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2", "cenas": cenas, **({"historia": True} if historia else {})}
    pasta = tmp_path / f"pausas_{historia}_{bool(pausas)}"
    pasta.mkdir(exist_ok=True)
    return m.Linha(p, str(pasta), teste=True)


def buracos(L):
    return [round(L.palavras[b][0][1] - L.palavras[a][-1][2], 3) for a, b in zip(L.ordem, L.ordem[1:])]


def test_no_atlas_o_buraco_entre_as_falas_e_o_deles(m, tmp_path):
    """15/11, o Chile no molde novo: o buraco entre as falas ficou em 0,50 s na mediana (20 de 27 acima de 0,35 s, até
    1,6 s depois das datas), porque a folga fixa entre as cenas, o silêncio das pontas de cada WAV e a pausa do modo se
    somavam. No Isso Virou História: 0,22 s depois de ponto. Agora o buraco é contado da última palavra de uma cena à
    primeira da seguinte, e a pausa do modo é o tempo total."""
    L = linha_de(m, tmp_path, True)
    # 117a (15/11, o Wedson no Chile refeito: "as frases tá engatando muito rápido uma na outra [...] tava lento, tava
    # dando uma paradinha [...] não dá para ter um meio termo"): depois do ponto, o meio-termo entre os 0,2 s e os 0,5 s
    # de antes; a cena que corta no meio da frase (a data com vírgula) continua emendada
    assert buracos(L) == [m.BURACO_DA_HISTORIA, m.BURACO_DEPOIS_DO_PONTO, m.BURACO_DEPOIS_DO_PONTO,
                          m.BURACO_DEPOIS_DO_PONTO]
    assert m.BURACO_DA_HISTORIA == 0.2 and m.BURACO_DEPOIS_DO_PONTO == 0.35

    com_pausas = linha_de(m, tmp_path, True, {0: 0.85, 3: 0.6})  # a pausa do modo continua sendo o tempo total
    assert buracos(com_pausas) == [0.85, m.BURACO_DEPOIS_DO_PONTO, m.BURACO_DEPOIS_DO_PONTO, 0.6]


def test_fora_do_atlas_novo_as_cenas_continuam_como_antes(m, tmp_path):
    L = linha_de(m, tmp_path, False, {0: 0.8})
    for i, (a, b) in enumerate(zip(L.ordem, L.ordem[1:])):
        extra = 0.8 if i == 0 else 0.0
        assert abs(L.inicio[b] - (L.inicio[a] + L.dur[a] + 0.12 + extra)) < 1e-9


# ----------------------------------------------------------------- 116b: a pintura sem quadriculado
def video_com_area(m, tmp_path, historia):
    p = {"titulo": "Área", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": False, "tema": "atlas2", "cenas": [
             {"id": "S01", "texto": "No século quinze, o sul era mapuche e o norte era inca.", "camera": [-68.0, -32.0, 1.2],
              "elementos": [{"tipo": "area", "estilo": "campo", "cor": "#4caf50", "em": "S01",
                             "pontos": [[-74.0, -38.0], [-64.0, -38.0], [-64.0, -48.0], [-74.0, -48.0]]}]}]}
    if historia:
        p["historia"] = True
    pasta = tmp_path / f"area_{historia}"
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def test_o_territorio_desenhado_sai_igual_ao_pais_pintado(m, tmp_path):
    """15/11, o Chile: o território desenhado à mão (a `area` de campo) tinha listras escuras e grossas na outra diagonal;
    junto do país pintado, as listras se cruzavam e quadriculavam. No Isso Virou História, todo território tem a mesma
    listrinha fina e clara. No Atlas novo, a área de campo e de região sai igual ao país pintado."""
    def miolo(v):
        cx = v.mapa.caixa(v.camera(2.0))
        x, y = (int(c) for c in v.mapa.para_tela(cx, -69.0, -43.0))
        return np.asarray(v.quadro(2.0).convert("L"), dtype=float)[y - 40:y + 40, x - 40:x + 40]

    sem, com = miolo(video_com_area(m, tmp_path, False)), miolo(video_com_area(m, tmp_path, True))
    assert sem.max() - sem.min() > 40  # hoje: as listras escuras do campo
    assert com.max() - com.min() < 30 and com.std() > 1.0  # no Atlas novo: a listrinha fina e clara, como no país


# ----------------------------------------------------------------- 116e: uma informação por vez
def video_lotado(m, tmp_path, historia, elementos):
    p = {"titulo": "Lotado", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
         "legendas": True, "tema": "atlas2", "cenas": [
             {"id": "S01", "texto": "Como o Chile ficou vinte e quatro vezes mais comprido que largo? São quatro mil e trezentos "
                                    "quilômetros de norte a sul.", "camera": [-70.0, -30.0, 1.2], "elementos": elementos}]}
    if historia:
        p["historia"] = True
    pasta = tmp_path / f"lotado_{historia}_{len(elementos)}"
    pasta.mkdir(exist_ok=True)
    return m.Video(p, m.Linha(p, str(pasta), teste=True))


def tipos_de_problema(m, v, t):
    return {a[1] for a in m.checar_instante(v, t)}


def test_no_atlas_novo_e_um_painel_por_vez(m, tmp_path):
    """15/11, o Chile: o número, a lupa e a legenda ao mesmo tempo deixavam a tela confusa. No Isso Virou História, entra
    uma informação por vez."""
    dois = [{"tipo": "contador", "valor": 4300, "sufixo": " km", "em": "S01", "pos": {"x": 760, "y": 500}},
            {"tipo": "carimbo", "texto": "O MAIS ESTREITO", "em": "S01", "pos": {"x": 300, "y": 900}}]
    com, sem = video_lotado(m, tmp_path, True, dois), video_lotado(m, tmp_path, False, dois)

    assert "lotado" in tipos_de_problema(m, com, 2.5)
    assert "lotado" not in tipos_de_problema(m, sem, 2.5)  # fora do Atlas novo, o limite de sempre (3)


def test_no_atlas_novo_o_titulo_fica_sozinho(m, tmp_path):
    """No Chile, a palavra "COMPRIDO" descia na vertical, letra por letra, junto do título."""
    elementos = [{"tipo": "titulo", "texto": "Como o Chile ficou\nvinte e quatro vezes mais comprido?", "em": "S01",
                  "ate": "S01:quatro+0.5"},
                 {"tipo": "carimbo", "texto": "O MAIS ESTREITO", "em": "S01", "pos": {"x": 540, "y": 900}}]
    v = video_lotado(m, tmp_path, True, elementos)

    assert "titulo" in tipos_de_problema(m, v, 1.0)


def test_no_atlas_novo_o_painel_parado_nao_passa_da_borda(m, tmp_path):
    """15/11, o Chile refeito: o contador "< 100 km / nos trechos mais estreitos" (no x 840) saía 24 px pela direita, e o
    "s" final ficava cortado; a conferência só acusava o painel com menos de 60% na tela."""
    def contador(x):
        return [{"tipo": "contador", "valor": 100, "prefixo": "< ", "sufixo": " km", "legenda": "nos trechos mais estreitos",
                 "em": "S01", "pos": {"x": x, "y": 660}}]

    (tmp_path / "b").mkdir()
    perto, dentro = video_lotado(m, tmp_path, True, contador(840)), video_lotado(m, tmp_path / "b", True, contador(700))
    antes = video_lotado(m, tmp_path, False, contador(840))
    t = perto.L.inicio["S01"] + 2.0

    assert "fora_da_tela" in tipos_de_problema(m, perto, t)
    assert "fora_da_tela" not in tipos_de_problema(m, dentro, t)
    assert "fora_da_tela" not in tipos_de_problema(m, antes, t)  # fora do Atlas novo, a régua de sempre (60%)


# ----------------------------------------------------------------- 116f: as animações combinadas
def test_o_desenho_de_epoca_se_mexe_de_leve(m, tmp_path):
    """15/11, o Chile: "os ícones animados também, ele não fez". Os bonecos de antes balançavam; o desenho de época
    tinha ficado parado. Ele volta a se mexer, mais de leve, sem a emoção."""
    v = video_com_desenhos(m, tmp_path, [{"tipo": "figurinha", "gerar": "a prussian grenadier", "tam": 400,
                                          "pos": {"x": 540, "y": 1000}, "em": "S01"}])

    def centro(t):
        a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)[700:1300, 300:780]
        ys, xs = np.nonzero((a[..., 2] > 160) & (a[..., 0] < 90))
        return ys.mean(), xs.mean()

    t = v.L.inicio["S01"] + 1.2
    (y0, x0), (y1, x1) = centro(t), centro(t + 0.5)
    assert abs(y1 - y0) + abs(x1 - x0) > 0.5  # se mexe
    assert abs(y1 - y0) < 12  # de leve


# ----------------------------------------------------------------- 116i: o desenho de época no lugar do ícone
def test_o_desenho_de_epoca_anda_como_o_navio_de_icone(m, tmp_path):
    """15/11, o Chile refeito: o veleiro era um ícone que navegava até o Estreito ("mover") e saiu como um barquinho
    branco. No Atlas, o navio vira desenho de época, e o desenho anda do mesmo jeito: de "pos" até "para", em "dur"."""
    v = video_com_desenhos(m, tmp_path, [{"tipo": "figurinha", "gerar": "a prussian grenadier", "tam": 300, "movimento": 0,
                                          "pos": {"x": 300, "y": 1000}, "em": "S01",
                                          "mover": {"em": "S01:exército", "para": {"x": 780, "y": 1000}, "dur": 1.0}}])

    def x_do_desenho(t):
        a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)[850:1150]
        _ys, xs = np.nonzero((a[..., 2] > 160) & (a[..., 0] < 90))
        return xs.mean()

    parte = v.L.tempo("S01:exército", "S01")
    assert abs(x_do_desenho(parte - 0.1) - 300) < 15  # parado no "pos" até a hora de andar
    assert abs(x_do_desenho(parte + 1.5) - 780) < 15  # chegou no "para"


# ----------------------------------------------------------------- 118: o que o vídeo 10 (Rio Amazonas) mostrou
def test_a_fala_seguinte_espera_o_fim_real_da_voz(m, tmp_path, monkeypatch):
    """16/11, o vídeo 10, aos 1:13: o reconhecedor resumiu "quilômetro quadrado" como "km²" e marcou o fim da fala 0,38 s
    antes do real; a cena seguinte entrou em cima ("as falas se misturaram"). O fim da fala vem do som de verdade."""
    import json
    import wave
    from pathlib import Path
    pasta = tmp_path / "voz"
    (pasta / "audio").mkdir(parents=True)
    taxa = 16000

    def gravar(cid, dur, voz_ate, fim_marcado):
        x = np.zeros(int(taxa * dur))
        i0, i1 = int(0.1 * taxa), int(voz_ate * taxa)
        x[i0:i1] = 0.3 * np.sin(2 * np.pi * 220 * np.arange(i1 - i0) / taxa)
        with wave.open(str(pasta / "audio" / f"{cid}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(taxa)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        (pasta / "audio" / f"{cid}.json").write_text(json.dumps({"words": [
            {"word": "por", "start": 0.1, "end": 0.5}, {"word": "km²", "start": 0.5, "end": fim_marcado}]}), encoding="utf-8")
        return dur

    duracoes = {"S01": gravar("S01", 2.2, 2.0, 1.6), "S02": gravar("S02", 1.4, 1.2, 1.2)}
    monkeypatch.setattr(m, "ffmpeg_bin", lambda: "ffmpeg")
    monkeypatch.setattr(m, "ffprobe_dur", lambda ff, wav: duracoes[Path(wav).stem])
    p = {"titulo": "Voz", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "legendas": False, "tema": "atlas2",
         "historia": True, "respiro_inicial": 0.0, "cenas": [
             {"id": "S01", "texto": "por km².", "fala": "por quilômetro quadrado.", "camera": [-60.0, -3.0, 2.0],
              "elementos": []},
             {"id": "S02", "texto": "Lá, a viagem.", "camera": [-60.0, -3.0, 2.0], "elementos": []}]}
    L = m.Linha(p, str(pasta))

    voz_da_s02 = L.inicio["S02"] + 0.1
    assert voz_da_s02 == pytest.approx(L.inicio["S01"] + 2.0 + m.BURACO_DEPOIS_DO_PONTO, abs=0.03)
    # o tempo é número do Python, e não do numpy: o numpy chegava ao filtro do globo (o GaussianBlur do PIL compara o raio
    # com (0, 0)) e o vídeo 10 quebrava na montagem
    assert type(L.inicio["S02"]) is float and type(L.total) is float
    assert all(type(x) is float for x in m.voz_no_wav(str(pasta / "audio" / "S01.wav")))


def test_no_atlas_o_x_sai_sempre_vermelho(m, tmp_path):
    """16/11, o vídeo 10: o Claude pintou os 5 X de branco ("cor": "#ffffff"), o mesmo erro das espadas do Chile."""
    v = video_com_desenhos(m, tmp_path, [{"tipo": "icone", "icone": "cross-mark", "cor": "#ffffff", "tam": 200,
                                          "pos": {"x": 540, "y": 1000}, "em": "S01"}])
    a = np.asarray(v.quadro(v.L.inicio["S01"] + 1.5).convert("RGB"), dtype=int)[900:1100, 440:640]
    vermelho = (a[..., 0] > 150) & (a[..., 1] < 90) & (a[..., 2] < 90)

    assert vermelho.sum() > 800


def test_o_desenho_que_anda_olha_para_onde_vai(m, tmp_path):
    """16/11, o vídeo 10: o avião andava de ré. O desenho que anda é pedido de lado, olhando para a direita; indo para a
    esquerda, o painel o vira; "virar" inverte, para o desenho que saiu do outro jeito."""
    import json
    from PIL import ImageDraw

    def nariz(elemento, nome):
        pasta = tmp_path / nome
        (pasta / "figurinhas").mkdir(parents=True)
        aviao = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(aviao)
        d.rectangle((20, 60, 380, 140), fill=AZUL_DA_FOTO + (255,))
        d.rectangle((330, 60, 380, 140), fill=(220, 30, 30, 255))  # o nariz, à direita
        aviao.save(pasta / "figurinhas" / "aviao.png")
        (pasta / "figurinhas" / "registro.json").write_text(json.dumps({"gerar:a plane": {"arquivo": "aviao.png"}}),
                                                             encoding="utf-8")
        p = {"titulo": "Avião", "arquivo_saida": "a.mp4", "voz": VOZ, "fps": 30, "palavras_por_minuto": 165,
             "legendas": False, "tema": "atlas2", "historia": True, "cenas": [
                 {"id": "S01", "texto": "Lá, a viagem é de barco ou de avião, e uma ponte não compensa.",
                  "camera": [16.0, 53.0, 1.5], "elementos": [elemento]}]}
        v = m.Video(p, m.Linha(p, str(pasta), teste=True))
        a = np.asarray(v.quadro(v.L.inicio["S01"] + 0.6).convert("RGB"), dtype=int)
        ys, xs = np.nonzero((a[..., 0] > 180) & (a[..., 1] < 70) & (a[..., 2] < 70))
        yb, xb = np.nonzero((a[..., 2] > 160) & (a[..., 0] < 90))
        return "direita" if xs.mean() > xb.mean() else "esquerda"

    base = {"tipo": "figurinha", "gerar": "a plane", "tam": 150, "movimento": 0, "pos": {"x": 540, "y": 900}, "em": "S01"}
    para_a_esquerda = {**base, "mover": {"em": "S01", "para": {"x": 200, "y": 900}, "dur": 4.0}}
    para_a_direita = {**base, "mover": {"em": "S01", "para": {"x": 900, "y": 900}, "dur": 4.0}}

    assert nariz(para_a_esquerda, "esq") == "esquerda"
    assert nariz(para_a_direita, "dir") == "direita"
    assert nariz({**para_a_direita, "virar": True}, "virado") == "esquerda"  # o desenho que saiu do outro jeito
