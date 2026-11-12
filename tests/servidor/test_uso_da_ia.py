"""12/11, pedido do Wedson: "tem como registrar quantos tokens ou quantos % se gastou em um vídeo? assim consigo precificar
cada vídeo x retorno".

No fim de cada chamada, o Claude Code manda o evento "result" com os tokens (entrada, cache e saída), o custo equivalente
em dólar pela tabela da API, a duração e as voltas. O painel lia esse evento e jogava o uso fora. Agora cada chamada anota
o uso na pasta do vídeo (uso-da-ia.json), com a etapa, e o log da etapa diz quanto gastou; a aba Métricas mostra o total
do vídeo por etapa, e o Placar põe o custo ao lado das views."""
import json
from pathlib import Path

from servidor import uso_da_ia
from servidor.claude import uso_do_resultado
from tests.servidor.apoio import cliente
from tests.servidor.test_embalagem import painel
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro

RESULTADO = {"type": "result", "is_error": False, "result": "ok", "session_id": "s", "duration_ms": 754000,
             "num_turns": 38, "total_cost_usd": 3.2104,
             "usage": {"input_tokens": 1200, "cache_creation_input_tokens": 85000, "cache_read_input_tokens": 1100000,
                       "output_tokens": 45000}}


def test_o_uso_vem_do_evento_final_do_claude():
    assert uso_do_resultado(RESULTADO) == {"entrada": 1200, "cache_criado": 85000, "cache_lido": 1100000, "saida": 45000,
                                           "custo_usd": 3.2104, "duracao_s": 754.0, "voltas": 38}
    assert uso_do_resultado({"type": "result", "result": "ok"}) is None  # versão que não informa: nada a anotar
    assert uso_do_resultado(None) is None


def test_o_resumo_do_video_soma_por_etapa(tmp_path):
    uso = uso_do_resultado(RESULTADO)
    uso_da_ia.anotar(tmp_path, "roteiro", "claude-opus-5-5", "xhigh", uso)
    uso_da_ia.anotar(tmp_path, "roteiro", "claude-opus-5-5", "xhigh", uso)  # a passada do humanizer, na mesma etapa
    uso_da_ia.anotar(tmp_path, "pacote", "claude-opus-5-5", "medium", {**uso, "custo_usd": 0.5})

    r = uso_da_ia.resumo(tmp_path)

    assert round(r["custo_usd"], 2) == 6.92 and r["chamadas"] == 3
    assert r["tokens"] == 3 * (1200 + 85000 + 1100000 + 45000)
    assert [(e["etapa"], e["chamadas"], round(e["custo_usd"], 2)) for e in r["por_etapa"]] == [("roteiro", 2, 6.42),
                                                                                                  ("pacote", 1, 0.5)]
    assert uso_da_ia.resumo(tmp_path / "vazio") is None
    assert "US$ 3,21" in uso_da_ia.frase(uso) and "1,23 mi de tokens" in uso_da_ia.frase(uso)


def test_a_etapa_anota_o_uso_no_video_e_o_placar_mostra_o_custo(tmp_path):
    app, claude, _ = painel(tmp_path, ["escreve"])
    claude.uso = uso_do_resultado(RESULTADO)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        esperar(c, video, 6, "esperando_aprovacao")
        metricas = c.get(f"/api/videos/{video['id']}/metricas").json()
        placar = c.get(f"/api/canais/{canal['id']}/placar").json()

    pasta = Path(video["pasta"])
    anotados = json.loads((pasta / uso_da_ia.ARQUIVO).read_text(encoding="utf-8"))
    assert anotados and all(a["etapa"] == "roteiro" and a["esforco"] == "xhigh" for a in anotados)
    assert any("Uso do Claude" in l.read_text(encoding="utf-8") for l in (pasta / "logs").glob("06-roteiro-*.log"))
    assert metricas["uso_da_ia"]["por_etapa"][0]["etapa"] == "roteiro"
    linha = next(v for v in placar["videos"] if v["id"] == video["id"])
    assert linha["custo_ia"] == round(sum(a["custo_usd"] for a in anotados), 4)


def test_correcao_pedida_pelo_wedson_soma_no_custo_do_mesmo_video(tmp_path):
    """"E quando a IA acha um problema e corrige, ou eu peço para corrigir, aparece com isso?" Aparece: toda chamada do
    Claude passa pelo mesmo ponto. Reprovar refaz a etapa, e o novo uso entra somado ao anterior, na mesma etapa."""
    app, claude, _ = painel(tmp_path, ["escreve"])
    claude.uso = uso_do_resultado(RESULTADO)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        video = criar_video(c, canal)
        rodar_roteiro(c, video)
        roteiro = esperar(c, video, 6, "esperando_aprovacao")
        antes = c.get(f"/api/videos/{video['id']}/metricas").json()["uso_da_ia"]
        c.post(f"/api/etapas/{roteiro['id']}/reprovar", json={"comentario": "Troque o gancho por uma pergunta."})
        rodar_roteiro(c, video)  # reprovada, a etapa fica pronta e volta para a fila
        esperar(c, video, 6, "esperando_aprovacao")
        depois = c.get(f"/api/videos/{video['id']}/metricas").json()["uso_da_ia"]

    assert depois["chamadas"] > antes["chamadas"]
    assert depois["custo_usd"] > antes["custo_usd"]
    assert [e["etapa"] for e in depois["por_etapa"]] == ["roteiro"]
