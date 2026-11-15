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
    assert abs(amarelo(com) - 1253) < 40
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


def test_a_linha_do_tempo_fica_no_alto_com_o_ano_a_regua_e_o_nome(m, tmp_path):
    v = video_com_ano(m, tmp_path)
    t = v.L.inicio["S01"] + 1.5
    a = np.asarray(v.quadro(t).convert("RGB"), dtype=int)

    creme = (a[..., 0] > 235) & (a[..., 1] > 228) & (a[..., 2] > 190)
    ys, xs = np.nonzero(creme[:500])
    ano = ys[(ys > 200) & (ys < 300)]
    xa = xs[(ys > 200) & (ys < 300)]
    assert len(ano) > 2000 and abs((xa.min() + xa.max()) / 2 - m.W / 2) < 20  # o ano, no meio
    assert ((ys > 390) & (ys < 420)).sum() > 600  # o nome do momento
    marcador = a[310:370, 530:551]
    dourado = (marcador[..., 0] > 200) & (marcador[..., 1] > 160) & (marcador[..., 2] < 130)
    assert dourado.sum() > 40  # o marcador dourado da régua


def test_a_regua_anda_devagar(m, tmp_path):
    v = video_com_ano(m, tmp_path)
    t = v.L.inicio["S01"] + 1.0
    a = np.asarray(v.quadro(t).convert("L"), dtype=float)[330:352, 250:500]
    b = np.asarray(v.quadro(t + 0.5).convert("L"), dtype=float)[330:352, 250:500]
    assert np.abs(a - b).mean() > 1.0


def test_o_ano_troca_com_a_historia(m, tmp_path):
    v = video_com_ano(m, tmp_path)

    def ano(t):
        return np.asarray(v.quadro(t).convert("L"), dtype=float)[205:295, 380:700]

    um, outro = ano(v.L.inicio["S01"] + 1.5), ano(v.L.inicio["S02"] + 1.5)
    assert np.abs(um - outro).mean() > 3.0  # 1740 virou 1742
    inicio = ano(v.L.inicio["S01"] + 0.02)
    assert inicio.mean() < um.mean()  # entra num fade curto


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


def test_a_viagem_sai_de_onde_a_aproximacao_parou(m, tmp_path):
    v = video_de_tomadas(m, tmp_path, True)
    passos = [v.camera(v.L.inicio["S04"] - 0.6 + i / 60)[2] for i in range(120)]

    assert max(abs(b / a - 1) for a, b in zip(passos, passos[1:])) < 0.03  # a viagem começa sem pulo de zoom
