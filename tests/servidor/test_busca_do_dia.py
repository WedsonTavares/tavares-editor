"""Tarefa 84, a busca do dia (pedido do Wedson em 13/11): "na frente do nome do canal, um botão de pesquisa: ele vai ao
YouTube e traz os vídeos mais quentes, os nichos e as hashtags mais altas do momento (naquele dia, ou até 2 dias antes),
numa pesquisa minuciosa, aprofundada e verificada, que faça sentido com o nicho do canal"; "confira se não é o mesmo vídeo
das pautas que já estão aí"; e "sem mexer no que já está feito".

A coleta vai pela YouTube Data API (a busca pela página do YouTube não filtra mais por data: conferido em 13/11), mede a
velocidade em views por hora, junta as hashtags e o que o canal modelo postou. O Claude pesquisa e escreve até 3 pautas; o
painel tira a que repete o que o canal já tem e junta as outras às pautas para aprovar, sem apagar as que já esperavam."""
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from servidor import busca_do_dia, pautas
from servidor.youtube import ContaDoYouTube
from tests.servidor.apoio import CHAVE_BOA, ClaudeFalso, SugestoesFalsas, cliente, montar
from tests.servidor.test_fila_e_roteiro import CANAL

AGORA = datetime(2026, 11, 13, 12, 0, tzinfo=timezone.utc)


def postado(horas: float, agora: datetime | None = None) -> str:
    return ((agora or AGORA) - timedelta(hours=horas)).strftime("%Y-%m-%dT%H:%M:%SZ")


def video(vid, titulo, horas, views, duracao="PT45S", tags=(), descricao="", agora=None):
    return {"id": vid, "snippet": {"title": titulo, "publishedAt": postado(horas, agora), "channelId": "UCoutro", "channelTitle": "Outro",
                                   "tags": list(tags), "description": descricao},
            "statistics": {"viewCount": str(views), "likeCount": str(views // 20), "commentCount": str(views // 200)},
            "contentDetails": {"duration": duracao}}


class GoogleDoDia:
    """A YouTube Data API com vídeos postados a tantas horas de "agora"."""

    def __init__(self, agora: datetime | None = None):
        self.agora = agora
        self.chamadas = []
        a = agora
        self.videos = {v["id"]: v for v in [
            # do canal modelo: as tags dele viram os termos em inglês
            video("m1", "Why Peru's coast is a desert", 5, 50_000, tags=("geography", "maps", "peru"), agora=a),
            video("m2", "The country with no rivers", 30, 120_000, tags=("geography", "maps"), agora=a),
            video("m3", "Old map facts", 240, 900_000, tags=("geography", "history"), agora=a),
            # achados pela busca
            video("a1", "O país que some do mapa", 10, 300_000, descricao="#curiosidades #mapa", agora=a),
            video("a2", "A cidade mais alta do mundo", 47, 423_000, descricao="#curiosidades", agora=a),
            video("a3", "Velho demais", 60, 1_000_000, descricao="#velho", agora=a),       # fora das 48 horas
            video("a4", "Documentário longo", 8, 2_000_000, duracao="PT10M", agora=a),     # não é Short
            video("b1", "The lake that vanished in a week", 2, 100_000, descricao="#geography #lake", agora=a),
        ]}

    def get_json(self, caminho: str, params: dict) -> dict:
        self.chamadas.append((caminho, {k: v for k, v in params.items() if k != "key"}))
        if caminho == "channels":
            return {"items": [{"id": "UCmodelo", "snippet": {"title": "Modelo"},
                               "contentDetails": {"relatedPlaylists": {"uploads": "UUmodelo"}}}]}
        if caminho == "playlistItems":
            return {"items": [{"snippet": {"title": self.videos[i]["snippet"]["title"]},
                               "contentDetails": {"videoId": i, "videoPublishedAt": self.videos[i]["snippet"]["publishedAt"]}}
                              for i in ("m1", "m2", "m3")]}
        if caminho == "search":
            ids = ["b1"] if params.get("relevanceLanguage") == "en" else ["a1", "a2", "a3", "a4"]
            return {"items": [{"id": {"videoId": i}, "snippet": {"channelId": "UCoutro", "channelTitle": "Outro",
                                                                 "title": self.videos[i]["snippet"]["title"]}} for i in ids]}
        if caminho == "videos":
            return {"items": [self.videos[i] for i in params["id"].split(",") if i in self.videos]}
        raise AssertionError(caminho)


CANAL_DO_DIA = {"nome": "Lupa no Mapa", "nicho_nome": "Curiosidades do mundo em mapas", "canal_modelo": "@GeoGlobeTales",
                "formato": "vertical"}


def conta_com_chave(tmp_path, google) -> ContaDoYouTube:
    conta = ContaDoYouTube(tmp_path / "perfil", google)
    conta.pasta.mkdir(parents=True)
    (conta.pasta / "youtube.json").write_text(json.dumps({"chave": CHAVE_BOA}), encoding="utf-8")
    return conta


def test_a_coleta_traz_o_mais_quente_das_ultimas_48_horas_pela_velocidade(tmp_path):
    google = GoogleDoDia()
    sugestoes = SugestoesFalsas(respostas={"curiosidades do mundo em mapas": ["curiosidades do mundo", "mapas curiosos"]})

    coleta = busca_do_dia.coletar(conta_com_chave(tmp_path, google), CANAL_DO_DIA, sugestoes, AGORA)

    buscas = [p for c, p in google.chamadas if c == "search"]
    assert {p["q"] for p in buscas if p.get("relevanceLanguage") == "pt"} == {"curiosidades do mundo em mapas", "curiosidades do mundo",
                                                                             "mapas curiosos"}
    assert {p["q"] for p in buscas if p.get("relevanceLanguage") == "en"} == {"geography", "maps"}  # as tags do modelo
    assert all(p["order"] == "viewCount" and p["videoDuration"] == "short" for p in buscas)
    assert all(p["publishedAfter"] == "2026-11-11T12:00:00Z" for p in buscas)  # as últimas 48 horas
    ranking = [v["id"] for v in coleta["videos"]]
    assert ranking[:4] == ["b1", "a1", "m1", "a2"]  # 50 mil por hora, 30 mil, 10 mil (o do modelo), 9 mil
    assert "a3" not in ranking and "a4" not in ranking  # passou das 48 horas; não é Short
    b1 = next(v for v in coleta["videos"] if v["id"] == "b1")
    assert b1["views_por_hora"] == 50_000 and b1["horas"] == pytest.approx(2.0)
    assert coleta["hashtags"][0]["hashtag"] == "#curiosidades"  # 723 mil views somadas
    assert [v["id"] for v in coleta["do_modelo"]] == ["m1", "m2"]  # o que o modelo postou nas 48 horas
    assert "The lake that vanished in a week" in busca_do_dia.para_o_pedido(coleta)


def test_o_brasil_tem_a_lista_dele_e_o_ruido_fica_de_fora(tmp_path):
    """13/11, a coleta de verdade no Lupa no Mapa: as buscas em português trouxeram 98 vídeos, e nenhum chegou ao top 40
    pela velocidade (o Brasil tem números menores que o mundo). Vinham também títulos em russo e híndi e as hashtags
    genéricas (#shorts) no topo. Agora o Brasil tem a lista dele, e o ruído fica de fora."""
    google = GoogleDoDia()
    google.videos["r1"] = video("r1", "Первые бюстгальтеры были гораздо приятнее", 3, 900_000, descricao="#shorts #history")
    google.videos["b2"] = video("b2", "Why maps lie about Greenland", 4, 200_000, descricao="#shorts #viral #geography")
    google.get_json_original = google.get_json

    def com_mais(caminho, params):
        dados = google.get_json_original(caminho, params)
        if caminho == "search" and params.get("relevanceLanguage") == "en":
            dados["items"] += [{"id": {"videoId": i}, "snippet": {"channelId": "UCoutro", "channelTitle": "Outro", "title": i}}
                               for i in ("r1", "b2")]
        return dados
    google.get_json = com_mais

    coleta = busca_do_dia.coletar(conta_com_chave(tmp_path, google), CANAL_DO_DIA, SugestoesFalsas(respostas={}), AGORA)

    origens = {v["id"]: v["origem"] for v in coleta["videos"]}
    assert origens == {"b1": "mundo", "b2": "mundo", "m1": "modelo", "m2": "modelo", "a1": "brasil", "a2": "brasil"}  # sem o r1
    hashtags = [h["hashtag"] for h in coleta["hashtags"]]
    assert "#shorts" not in hashtags and "#viral" not in hashtags and "#geography" in hashtags
    texto = busca_do_dia.para_o_pedido(coleta)
    assert texto.index("Lá fora") < texto.index("Why maps lie about Greenland") < texto.index("No Brasil") < texto.index("O país que some do mapa")


def test_sem_a_chave_do_youtube_a_busca_explica(tmp_path):
    conta = ContaDoYouTube(tmp_path / "perfil", GoogleDoDia())

    with pytest.raises(busca_do_dia.SemChaveParaABusca) as erro:
        busca_do_dia.coletar(conta, CANAL_DO_DIA, SugestoesFalsas(), AGORA)

    assert "chave do YouTube" in str(erro.value)


@pytest.mark.parametrize("nova, existente, repete", [
    ("Por que a estrada mais longa do mundo tem um buraco no Darién?", "Tampão de Darién: o buraco na estrada mais longa do mundo", True),
    ("El Niño 2026: o que acontece se o vento do Pacífico parar?", "El Niño 2026: o que acontece se o vento do Pacífico parar?", True),
    ("Por que o Lago Titicaca está secando?", "Tampão de Darién: o buraco na estrada mais longa do mundo", False),
    ("O país mais frio do mundo", "O rio mais longo do mundo", False),  # só "mundo" em comum
])
def test_a_trava_contra_repetir_o_que_o_canal_ja_tem(nova, existente, repete):
    achada = busca_do_dia.parecida({"titulo": nova}, [{"titulo": existente}])

    assert (achada is not None) == repete


def pauta_do_dia(titulo, fontes=("https://exemplo.org/a", "https://exemplo.org/b")):
    return {"titulo": titulo, "tema": "o assunto", "original": "The lake that vanished in a week", "views_do_original": "100 mil em 2 h",
            "por_que_agora": "100 mil views em 2 horas, o mais rápido do nicho hoje", "vale_ate": "2026-11-15",
            "notas": "- o lago secou em uma semana", "fontes": list(fontes)}


def test_as_pautas_do_dia_entram_para_aprovar_sem_apagar_as_que_ja_esperavam(tmp_path):
    (tmp_path / pautas.ARQUIVO).write_text(json.dumps([
        {"numero": 6, "titulo": "Tampão de Darién: o buraco na estrada mais longa do mundo", "aprovada": None, "lote": "2026-11-10T10:00"},
        {"numero": 7, "titulo": "A ilha que muda de país", "aprovada": True},
        {"numero": 8, "titulo": "O deserto que já foi mar", "aprovada": False},
    ], ensure_ascii=False), encoding="utf-8")
    (tmp_path / busca_do_dia.ARQUIVO_DA_IA).write_text(json.dumps({"pautas": [
        pauta_do_dia("O lago que sumiu em uma semana"),
        pauta_do_dia("Por que a estrada mais longa do mundo tem um buraco no Darién?"),  # repete a 06
        pauta_do_dia("O vulcão que acordou ontem", fontes=()),                          # sem fonte
        pauta_do_dia("A cidade que afundou 1 metro"),
        pauta_do_dia("O rio que corre para trás"),
        pauta_do_dia("A ponte mais alta do planeta"),                                    # passou das 3 que entram
    ]}, ensure_ascii=False), encoding="utf-8")

    r = busca_do_dia.receber(tmp_path, ultimo_video=9, videos=[{"titulo": "O deserto mais seco"}], hoje="2026-11-13")

    lista = pautas.ler(tmp_path)
    assert [p["numero"] for p in lista] == [6, 7, 10, 11, 12]  # a 06 que esperava continua; as novas vêm depois do vídeo 9
    novas = [p for p in lista if p.get("do_dia")]
    assert [p["titulo"] for p in novas] == ["O lago que sumiu em uma semana", "A cidade que afundou 1 metro",
                                            "O rio que corre para trás"]
    assert all(p["aprovada"] is None and p["do_dia"] == "2026-11-13" and p["vale_ate"] == "2026-11-15" for p in novas)
    assert "Por que agora: 100 mil views em 2 horas" in novas[0]["notas"] and "https://exemplo.org/a" in novas[0]["notas"]
    assert r["entraram"] == 3 and r["repetidas"] == ["Por que a estrada mais longa do mundo tem um buraco no Darién?"]
    assert r["sem_fonte"] == ["O vulcão que acordou ontem"]


def esperar_a_busca(c, canal_id, limite=10.0) -> dict:
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        estado = c.get(f"/api/canais/{canal_id}/busca-do-dia").json()
        if not estado["rodando"] and estado.get("ultima"):
            return estado
        time.sleep(0.05)
    raise AssertionError("a busca do dia não terminou")


def painel_com_canal(tmp_path, claude, google=None, chave=True):
    app, *_ = montar(tmp_path, claude=claude, google=google or GoogleDoDia(agora=datetime.now(timezone.utc)),
                     sugestoes=SugestoesFalsas(respostas={}))
    c = cliente(app)
    c.__enter__()
    perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
    nicho = c.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": "Curiosidades do mundo em mapas"}).json()
    canal = c.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
    if chave:
        assert c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA}).status_code == 200
    return c, canal


def test_o_botao_busca_pesquisa_e_as_pautas_do_dia_aparecem_para_aprovar(tmp_path):
    claude = ClaudeFalso(cenarios=["busca_do_dia"], uso={"entrada": 10, "saida": 2000, "custo_usd": 1.2})
    c, canal = painel_com_canal(tmp_path, claude)
    try:
        pasta = Path(canal["pasta"])
        (pasta / pautas.ARQUIVO).write_text(json.dumps([{"numero": 1, "titulo": "Tampão de Darién: o buraco na estrada mais "
                                                         "longa do mundo", "aprovada": None}], ensure_ascii=False), encoding="utf-8")

        assert c.post(f"/api/canais/{canal['id']}/busca-do-dia").status_code == 202
        estado = esperar_a_busca(c, canal["id"])
        lista = c.get(f"/api/canais/{canal['id']}/pautas").json()
    finally:
        c.__exit__(None, None, None)

    assert estado["ultima"]["erro"] is None and estado["ultima"]["entraram"] == 2
    assert estado["ultima"]["repetidas"] == ["Darién: o buraco que corta a estrada mais longa do mundo"]
    assert [p["numero"] for p in lista] == [1, 2, 3]  # a que já esperava fica
    do_dia = [p for p in lista if p["do_dia"]]
    assert len(do_dia) == 2 and all(p["aprovada"] is None and p["vale_ate"] and p["por_que_agora"] for p in do_dia)
    pedido = claude.chamadas[-1]
    assert pedido.pasta == pasta and pedido.esforco == "xhigh"
    assert "The lake that vanished in a week" in pedido.texto  # a coleta vai no pedido
    assert "Tampão de Darién" in pedido.texto  # e o que o canal já tem, para não repetir
    uso = json.loads((pasta / "uso-da-ia.json").read_text(encoding="utf-8"))
    assert uso[-1]["etapa"] == "busca do dia"
    assert list((pasta / busca_do_dia.PASTA).glob("*/coleta.md"))  # a coleta fica guardada


def test_sem_chave_o_botao_explica_e_nao_chama_o_claude(tmp_path):
    claude = ClaudeFalso(cenarios=["busca_do_dia"])
    c, canal = painel_com_canal(tmp_path, claude, chave=False)
    try:
        r = c.post(f"/api/canais/{canal['id']}/busca-do-dia")
    finally:
        c.__exit__(None, None, None)

    assert r.status_code == 409 and "chave do YouTube" in r.json()["detail"]
    assert claude.chamadas == []


def test_com_a_busca_rodando_nao_comeca_outra_nem_o_painel_reinicia(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    c, canal = painel_com_canal(tmp_path, claude)
    try:
        assert c.post(f"/api/canais/{canal['id']}/busca-do-dia").status_code == 202
        fim = time.monotonic() + 5
        while not claude.chamadas and time.monotonic() < fim:
            time.sleep(0.05)
        segunda = c.post(f"/api/canais/{canal['id']}/busca-do-dia")
        reiniciar = c.post("/api/sistema/reiniciar")
        claude.liberar.set()
        esperar_a_busca(c, canal["id"])
    finally:
        c.__exit__(None, None, None)

    assert segunda.status_code == 409 and reiniciar.status_code == 409
    assert "busca do dia" in reiniciar.json()["detail"]
