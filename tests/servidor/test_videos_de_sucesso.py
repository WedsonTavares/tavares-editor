"""Tarefa 120, os vídeos de sucesso do nicho (pedido do Wedson em 16/11): "tentei escolher vídeos pra criar mas não deu";
"o certo não seria trazer vídeos"; "ao invés de pautas, pegue o nicho do canal e traga vídeos muito bem sucedidos e vídeos
que estão quentes, ou seja, sucesso".

No cartão do nicho da pesquisa, o botão traz os vídeos de verdade do nicho em duas listas: os que mais deram certo (o
último ano, pelas views) e os quentes agora (os últimos 7 dias, pelas views por dia). "Fazer este vídeo" cria o vídeo no
canal escolhido, com o original anotado como modelo no CONTEXTO.md."""
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from servidor import videos_de_sucesso
from servidor.youtube import ContaDoYouTube, ErroDoGoogle
from tests.servidor.apoio import CHAVE_BOA, GRAVADO, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal

AGORA = datetime(2026, 11, 16, 12, 0, tzinfo=timezone.utc)
HIPER, EXPARTA = "UChiperfocando0000000001", "UCexparta000000000000001"

NICHO = {"nome": "E se o Brasil...? Geopolítica hipotética em mapa", "canais": [HIPER, EXPARTA], "calor": "quente"}
CANDIDATOS = [
    {"canal_id": HIPER, "nome": "Hiperfocando", "formato": "vertical",
     "top": [{"titulo": "E se o Brasil quisesse? #brasil #curiosidades", "views": 2_080_646, "link": "https://www.youtube.com/watch?v=h1"},
             {"titulo": "E se Brasil e Argentina virassem um só? #curiosidades #brasil", "views": 213_274,
              "link": "https://www.youtube.com/watch?v=h2"}]},
    {"canal_id": EXPARTA, "nome": "exparta", "formato": "vertical",
     "top": [{"titulo": "E se o Brasil conquistasse a America do Sul 🇧🇷", "views": 183_000, "link": "https://www.youtube.com/watch?v=e1"}]},
]


def _video(vid, titulo, dias, views, canal_id="UCoutro", canal="Outro", duracao="PT50S", agora=None):
    publicado = ((agora or AGORA) - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id": vid, "snippet": {"title": titulo, "publishedAt": publicado, "channelId": canal_id, "channelTitle": canal,
                                   "description": ""},
            "statistics": {"viewCount": str(views), "likeCount": "0", "commentCount": "0"},
            "contentDetails": {"duration": duracao}}


class GoogleDoNicho:
    """A YouTube Data API do nicho: os canais do nicho, os envios deles e as duas buscas (o último ano e os 7 dias)."""

    def __init__(self, agora: datetime | None = None, cota_acaba_na_busca: bool = False):
        a = self.agora = agora or AGORA
        self.cota_acaba_na_busca = cota_acaba_na_busca
        self.chamadas = []
        self.videos = {v["id"]: v for v in [
            _video("h1", "E se o Brasil quisesse? #brasil #curiosidades", 6, 2_080_646, HIPER, "Hiperfocando", agora=a),
            _video("h2", "E se Brasil e Argentina virassem um só? #curiosidades", 3, 213_274, HIPER, "Hiperfocando", agora=a),
            _video("h3", "E se cada estado virasse um país?", 1, 50_000, HIPER, "Hiperfocando", agora=a),  # só nos envios
            _video("e1", "E se o Brasil conquistasse a America do Sul 🇧🇷", 5, 183_000, EXPARTA, "exparta", agora=a),
            _video("s1", "E se o Brasil fosse uma potência?", 200, 5_000_000, agora=a),     # o sucesso do ano
            _video("s2", "E se o Brasil tivesse bomba atômica?", 2, 400_000, agora=a),       # o quente de outro canal
            _video("s3", "Documentário: o Brasil que poderia ter sido", 30, 900_000, duracao="PT10M", agora=a),  # não é Short
            _video("r1", "Что если бы Бразилия напала", 1, 1_000_000, agora=a),              # fora do nosso alfabeto
        ]}
        self.envios = {"UUhiperfocando0000000001": ["h1", "h2", "h3"], "UUexparta000000000000001": ["e1"]}

    def get_json(self, caminho: str, params: dict) -> dict:
        self.chamadas.append((caminho, {k: v for k, v in params.items() if k != "key"}))
        if caminho == "channels":
            return {"items": [{"id": i, "snippet": {"title": i}, "statistics": {},
                               "contentDetails": {"relatedPlaylists": {"uploads": "UU" + i[2:]}}} for i in params["id"].split(",")]}
        if caminho == "playlistItems":
            ids = self.envios.get(params["playlistId"], [])
            return {"items": [{"snippet": {"title": self.videos[i]["snippet"]["title"]},
                               "contentDetails": {"videoId": i, "videoPublishedAt": self.videos[i]["snippet"]["publishedAt"]}}
                              for i in ids]}
        if caminho == "search":
            if self.cota_acaba_na_busca:
                raise ErroDoGoogle(403, json.loads((GRAVADO / "erro_cota.json").read_text(encoding="utf-8")))
            desde = datetime.fromisoformat(params["publishedAfter"].replace("Z", "+00:00"))
            ids = ["s2", "h2", "r1"] if self.agora - desde <= timedelta(days=8) else ["s1", "h1", "s3", "s2"]
            return {"items": [{"id": {"videoId": i}, "snippet": {"channelId": self.videos[i]["snippet"]["channelId"],
                                                                 "channelTitle": "x", "title": self.videos[i]["snippet"]["title"]}}
                              for i in ids]}
        if caminho == "videos":
            return {"items": [self.videos[i] for i in params["id"].split(",") if i in self.videos]}
        raise AssertionError(caminho)


def conta_com_chave(tmp_path, google) -> ContaDoYouTube:
    conta = ContaDoYouTube(tmp_path / "perfil", google)
    conta.pasta.mkdir(parents=True)
    (conta.pasta / "youtube.json").write_text(json.dumps({"chave": CHAVE_BOA}), encoding="utf-8")
    return conta


def test_traz_os_que_mais_deram_certo_e_os_quentes_do_nicho(tmp_path):
    google = GoogleDoNicho()

    coleta = videos_de_sucesso.coletar(conta_com_chave(tmp_path, google), NICHO, CANDIDATOS, AGORA)

    buscas = [p for c, p in google.chamadas if c == "search"]
    assert sorted({p["q"] for p in buscas}) == sorted(["E se o Brasil quisesse?", "E se Brasil e Argentina virassem um só?",
                                                       "E se o Brasil conquistasse a America do Sul"])  # sem hashtag nem emoji
    assert len(buscas) == 6 and all(p["order"] == "viewCount" and p["videoDuration"] == "short" for p in buscas)
    assert {p["publishedAfter"] for p in buscas} == {"2025-11-16T12:00:00Z", "2026-11-09T12:00:00Z"}  # o ano e os 7 dias
    assert [v["id"] for v in coleta["sucesso"]] == ["s1", "h1", "s2", "h2", "e1", "h3"]  # pelas views
    assert [v["id"] for v in coleta["quentes"]] == ["h1", "s2", "h2", "h3", "e1"]       # pelas views por dia, só os 7 dias
    todos = {v["id"]: v for v in coleta["sucesso"]}
    assert "s3" not in todos and "r1" not in todos  # o vídeo longo no nicho de Shorts; o título em russo
    h1 = todos["h1"]
    assert h1["views_por_dia"] == 346_774 and h1["dias"] == 6 and h1["do_nicho"] and h1["canal"] == "Hiperfocando"
    assert h1["link"] == "https://www.youtube.com/shorts/h1" and h1["sugestao"] == "E se o Brasil quisesse?"
    assert not todos["s1"]["do_nicho"]
    assert coleta["nicho"] == NICHO["nome"] and coleta["unidades"] > 0


def test_sem_a_chave_do_youtube_recusa_e_diz_o_que_fazer(tmp_path):
    conta = ContaDoYouTube(tmp_path / "perfil", GoogleDoNicho())

    with pytest.raises(videos_de_sucesso.SemChave, match="chave do YouTube"):
        videos_de_sucesso.coletar(conta, NICHO, CANDIDATOS, AGORA)


def test_a_cota_que_acaba_na_busca_segue_com_os_videos_do_nicho(tmp_path):
    coleta = videos_de_sucesso.coletar(conta_com_chave(tmp_path, GoogleDoNicho(cota_acaba_na_busca=True)), NICHO, CANDIDATOS, AGORA)

    assert [v["id"] for v in coleta["sucesso"]] == ["h1", "h2", "e1", "h3"]
    assert any("cota" in a for a in coleta["avisos"])


def _pesquisa_guardada(tmp_path, perfil_id: int) -> int:
    pasta = tmp_path / "pesquisa"
    pasta.mkdir()
    (pasta / "pedido.json").write_text(json.dumps({"tema": "", "janela_dias": 12, "criada_em": "2026-11-11T01:20:14"}), encoding="utf-8")
    (pasta / "resultado.json").write_text(json.dumps({"candidatos": CANDIDATOS, "promissores": [], "descartados": {}, "janela_dias": 12,
                                                      "nichos": [NICHO], "avisos": []}), encoding="utf-8")
    with sqlite3.connect(tmp_path / "dados" / "tavares.db") as con:
        cur = con.execute("INSERT INTO pesquisa (perfil_id, nicho_id, tema, pasta, estado, mensagem, criada_em) "
                          "VALUES (?, NULL, '', ?, 'concluida', NULL, '2026-11-11 01:20:14')", (perfil_id, str(pasta)))
        return cur.lastrowid


def test_o_botao_do_nicho_traz_os_videos_e_guarda_na_pasta_da_pesquisa(tmp_path):
    app, *_ = montar(tmp_path, google=GoogleDoNicho(agora=datetime.now(timezone.utc)))
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        assert c.put(f"/api/perfis/{perfil['id']}/youtube", json={"chave": CHAVE_BOA}).status_code == 200
        pesquisa = _pesquisa_guardada(tmp_path, perfil["id"])
        url = f"/api/pesquisas/{pesquisa}/nichos/0/videos"

        assert c.get(url).status_code == 404  # ainda não buscou: só no clique

        r = c.post(url)
        assert r.status_code == 200, r.text
        dados = r.json()
        assert dados["sucesso"][0]["id"] == "s1" and dados["quentes"][0]["id"] == "h1"
        assert c.get(url).json() == dados  # fica guardada: abrir de novo não gasta a cota
        assert (tmp_path / "pesquisa" / "videos-de-sucesso" / "nicho-01.json").exists()
        assert c.post(f"/api/pesquisas/{pesquisa}/nichos/5/videos").status_code == 404


def test_sem_a_chave_a_rota_explica(tmp_path):
    app, *_ = montar(tmp_path, google=GoogleDoNicho())
    with cliente(app) as c:
        perfil = c.post("/api/perfis", json={"nome": "Wedson", "pasta_estudio": str(tmp_path / "estudio")}).json()
        pesquisa = _pesquisa_guardada(tmp_path, perfil["id"])

        r = c.post(f"/api/pesquisas/{pesquisa}/nichos/0/videos")

        assert r.status_code == 409 and "chave do YouTube" in r.json()["detail"]


def test_fazer_este_video_anota_o_modelo_no_contexto_do_video(tmp_path):
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        modelo = {"titulo": "E se o Brasil quisesse? #brasil #curiosidades", "link": "https://www.youtube.com/shorts/h1",
                  "views": 2_080_646, "canal": "Hiperfocando"}

        r = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "E se o Brasil quisesse dominar a América do Sul?",
                                                               "modelo": modelo})
        assert r.status_code == 201, r.text
        sem = c.post(f"/api/canais/{canal['id']}/videos", json={"titulo": "Piratas"}).json()

        contexto = (Path(r.json()["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")
        # 17/11, o vídeo 11 do Lupa no Mapa: saía "do canal Mapa Verso. com 16.343.189 views" (o ponto do milhar trocava a vírgula)
        assert "do canal Hiperfocando, com 2.080.646 views: https://www.youtube.com/shorts/h1" in contexto
        assert "sem copiar" in contexto
        assert "shorts/h1" not in (Path(sem["pasta"]) / "CONTEXTO.md").read_text(encoding="utf-8")


def test_o_mesmo_video_de_sucesso_nao_vira_dois_videos_no_canal(tmp_path):
    """17/11: "Fazer este vídeo" só criava, sem pôr o roteiro na fila; nada aparecia no Monitor, e o segundo clique criou
    o mesmo vídeo de novo (o 11 e o 12 do Lupa no Mapa, os dois do "E se o Brasil invadisse a Noruega?")."""
    app, *_ = montar(tmp_path)
    with cliente(app) as c:
        canal = criar_canal(c, tmp_path)
        pedido = {"titulo": "E se o Brasil invadisse a Noruega?", "comecar": True,
                  "modelo": {"titulo": "E Se o Brasil Invadisse a Noruega?", "link": "https://www.youtube.com/shorts/PeK9bymW0E8",
                             "views": 16_343_189, "canal": "Mapa Verso"}}
        primeiro = c.post(f"/api/canais/{canal['id']}/videos", json=pedido)
        assert primeiro.status_code == 201, primeiro.text

        de_novo = c.post(f"/api/canais/{canal['id']}/videos", json={**pedido, "titulo": "Outro título"})

        assert de_novo.status_code == 409
        assert f"vídeo {primeiro.json()['numero']:02d}" in de_novo.json()["detail"]
        assert len(c.get(f"/api/canais/{canal['id']}/videos").json()) == 1
