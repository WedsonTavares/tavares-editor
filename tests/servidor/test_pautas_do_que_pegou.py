"""12/11, pedido do Wedson ("vamos otimizar com base em evidências"): as pautas novas olhavam só o canal modelo. No Roma em
Mapas, "Como Roma secou um lago para plantar?" fez 1.536 views, 37% do canal, e a regra da Fábrica diz que um vídeo que
pegou pede variações do mesmo tema e do mesmo título. Agora o pedido das pautas traz os mais vistos do nosso canal."""
import json
from pathlib import Path

from servidor import metricas
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_etapas_do_canal import canal_estudando, esperar, etapa


def video(tmp_path, numero, titulo, views, publicado=None):
    pasta = tmp_path / f"{numero:02d} - {titulo}"
    pasta.mkdir(parents=True)
    if views is not None:
        (pasta / "metricas.json").write_text(json.dumps([{"data": "2026-11-12T11:59", "visualizacoes": views, "curtidas": 1,
                                                           "comentarios": 0}]), encoding="utf-8")
    if publicado:
        (pasta / "pacote.json").write_text(json.dumps({"titulo": publicado}), encoding="utf-8")
    return {"id": numero, "numero": numero, "titulo": titulo, "pasta": str(pasta)}


def test_os_mais_vistos_do_canal_com_a_parte_de_cada_um(tmp_path):
    videos = [video(tmp_path, 1, "Piratas", 633, "Como Roma acabou com os piratas em 3 meses?"),
              video(tmp_path, 5, "Lago", 1536, "Como Roma secou um lago para plantar?"),
              video(tmp_path, 7, "Ponte", 442),
              video(tmp_path, 9, "Batalha", None)]  # sem leitura: fica de fora

    texto = metricas.os_que_pegaram(videos, quantos=2)

    assert texto.splitlines() == ['- 05. "Como Roma secou um lago para plantar?": 1.536 views, 59% do canal',
                                  '- 01. "Como Roma acabou com os piratas em 3 meses?": 633 views, 24% do canal']
    assert metricas.os_que_pegaram([video(tmp_path / "vazio", 1, "Nada", None)]) == ""


def test_o_pedido_das_pautas_traz_o_que_pegou_no_nosso_canal(tmp_path):
    claude = ClaudeFalso(cenarios=["micropublico", "formato", "pautas"])
    app, *_ = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        canal = canal_estudando(c, tmp_path)
        c.post("/api/fila/retomar")
        esperar(c, canal, 4, "concluida")
        c.post(f"/api/etapas/{etapa(c, canal, 5)['id']}/rodar")
        esperar(c, canal, 5, "esperando_aprovacao")

    pedido = claude.chamadas[2].texto
    assert "O que mais pegou no nosso canal" in pedido and "variações" in pedido
    assert "ainda sem views" in pedido  # canal novo: o pedido diz que ainda não tem leitura
