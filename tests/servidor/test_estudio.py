"""Estúdio: nichos com o nome e canais numerados, cada pasta com o seu manifesto."""
import json

import pytest
from pathlib import Path

CANAL = {"nome": "Roma em Mapas", "canal_modelo": "https://www.youtube.com/@MapExtraa", "formato": "vertical",
         "estilo": "mapa", "voz": {"id": "7de80535", "nome": "IA"}}


def criar_perfil(painel, nome="Wedson"):
    return painel.cliente.post("/api/perfis", json={"nome": nome, "pasta_estudio": str(painel.raiz / "estudio" / nome)}).json()


def criar_nicho(painel, perfil, nome="História e impérios em mapas", **extra):
    return painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos", json={"nome": nome, **extra})


def test_criar_nicho_cria_a_pasta_com_o_nome_e_o_manifesto(painel):
    perfil = criar_perfil(painel)

    r = criar_nicho(painel, perfil)

    assert r.status_code == 201, r.text
    pasta = Path(perfil["pasta_estudio"]) / "História e impérios em mapas"
    assert json.loads((pasta / "nicho.json").read_text(encoding="utf-8"))["id"] == r.json()["id"]


def test_nicho_pode_ficar_numa_pasta_escolhida_pela_janela(painel):
    perfil = criar_perfil(painel)
    painel.sistema.pasta_para_escolher = painel.raiz / "Disco D"
    painel.cliente.post("/api/sistema/escolher-pasta", json={})

    r = criar_nicho(painel, perfil, pasta_base=str(painel.raiz / "Disco D"))

    assert r.status_code == 201, r.text
    assert (painel.raiz / "Disco D" / "História e impérios em mapas" / "nicho.json").exists()


def test_pasta_que_nao_veio_da_janela_nem_do_perfil_e_recusada(painel):
    perfil = criar_perfil(painel)

    r = criar_nicho(painel, perfil, pasta_base=str(painel.raiz / "qualquer"))

    assert r.status_code == 403
    assert not (painel.raiz / "qualquer").exists()


def test_canais_sao_numerados_seguindo_o_maior_numero_que_ja_existe(painel):
    perfil = criar_perfil(painel)
    nicho = criar_nicho(painel, perfil).json()
    primeiro = painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
    (Path(nicho["pasta"]) / "07 - Feito à mão").mkdir()

    segundo = painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json={**CANAL, "nome": "Grécia em Mapas"}).json()

    assert Path(primeiro["pasta"]).name == "01 - Roma em Mapas"
    assert Path(segundo["pasta"]).name == "08 - Grécia em Mapas"


def test_nomes_sao_limpos_para_o_windows(painel):
    perfil = criar_perfil(painel)
    nomes = {"Roma: o fim?": "Roma - o fim", "CON": "CON_", "con.txt": "con_.txt", "teste. ": "teste",
             '<A> "B" | C*': "A B C", "../../etc": "etc"}

    for pedido, esperado in nomes.items():
        r = criar_nicho(painel, perfil, nome=pedido)
        assert Path(r.json()["pasta"]).name == esperado, pedido


def test_canal_guarda_modelo_formato_estilo_e_voz(painel):
    perfil = criar_perfil(painel)
    nicho = criar_nicho(painel, perfil).json()

    canal = painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()

    manifesto = json.loads((Path(canal["pasta"]) / "canal.json").read_text(encoding="utf-8"))
    assert {k: manifesto[k] for k in ("canal_modelo", "formato", "estilo", "voz")} == \
           {k: CANAL[k] for k in ("canal_modelo", "formato", "estilo", "voz")}


def test_estudio_mostra_nichos_e_canais_do_perfil(painel):
    perfil = criar_perfil(painel)
    nicho = criar_nicho(painel, perfil).json()
    painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL)

    estudio = painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()

    assert [(n["nome"], [(c["numero"], c["nome"]) for c in n["canais"]]) for n in estudio["nichos"]] == \
           [("História e impérios em mapas", [(1, "Roma em Mapas")])]


def test_um_perfil_nao_enxerga_o_estudio_do_outro(painel):
    wedson, dini = criar_perfil(painel, "Wedson"), criar_perfil(painel, "Dini")
    criar_nicho(painel, wedson)

    assert painel.cliente.get(f"/api/perfis/{dini['id']}/estudio").json()["nichos"] == []


def url_de_canais(painel):
    nicho = criar_nicho(painel, criar_perfil(painel)).json()
    return f"/api/nichos/{nicho['id']}/canais"


def test_formato_desconhecido_e_recusado(painel):
    assert painel.cliente.post(url_de_canais(painel), json={**CANAL, "formato": "quadrado"}).status_code == 422


def test_estilo_indisponivel_e_recusado_com_o_motivo(painel):
    r = painel.cliente.post(url_de_canais(painel), json={**CANAL, "estilo": "colagem-historica"})

    assert r.status_code == 400 and "Higgsfield" in r.json()["detail"]


def test_estilo_de_outro_formato_e_recusado(painel):
    r = painel.cliente.post(url_de_canais(painel), json={**CANAL, "estilo": "documentario"})  # documentário é só Longo

    assert r.status_code == 400 and "Longo" in r.json()["detail"]


def test_dois_pedidos_ao_mesmo_tempo_nao_pegam_o_mesmo_numero(painel):
    from concurrent.futures import ThreadPoolExecutor
    url = url_de_canais(painel)

    with ThreadPoolExecutor(8) as ex:
        canais = list(ex.map(lambda i: painel.cliente.post(url, json={**CANAL, "nome": f"Canal {i}"}).json(), range(8)))

    assert sorted(c["numero"] for c in canais) == list(range(1, 9))


def test_pasta_feita_a_mao_com_ano_nao_entra_na_numeracao(painel):
    perfil = criar_perfil(painel)
    nicho = criar_nicho(painel, perfil).json()
    (Path(nicho["pasta"]) / "1914 - Notas").mkdir()

    canal = painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()

    assert canal["numero"] == 1


def test_nicho_nao_pode_ir_para_o_estudio_de_outro_perfil(painel):
    wedson, dini = criar_perfil(painel, "Wedson"), criar_perfil(painel, "Dini")
    painel.sistema.pasta_para_escolher = Path(dini["pasta_estudio"])
    painel.cliente.post("/api/sistema/escolher-pasta", json={})

    r = criar_nicho(painel, wedson, pasta_base=dini["pasta_estudio"])

    assert r.status_code == 403


def test_idioma_da_voz_fica_guardado(painel):
    perfil = criar_perfil(painel)
    nicho = criar_nicho(painel, perfil).json()
    painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json={**CANAL, "voz": {**CANAL["voz"], "idioma": "pt"}})

    canal = painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"][0]["canais"][0]

    assert canal["voz"]["idioma"] == "pt"


def test_catalogo_traz_os_oito_estilos_com_a_situacao(painel):
    estilos = {e["id"]: e for e in painel.cliente.get("/api/estilos").json()}

    assert len(estilos) == 8  # tarefa 102: o Material dinâmico, do perfil da Edilaine
    assert estilos["mapa"]["disponivel"] and estilos["documentario"]["disponivel"] and estilos["dinamico"]["disponivel"]
    assert "versão 2" in estilos["desenho-history-in-bold"]["motivo"]
    assert all("Higgsfield" in e["motivo"] for e in estilos.values() if e["id"] not in
               ("mapa", "documentario", "dinamico", "desenho-history-in-bold"))


def test_vozes_vem_do_voicestudio(painel):
    assert [v["nome"] for v in painel.cliente.get("/api/vozes").json()] == ["IA", "Dini"]


def test_amostra_da_voz_vem_do_voicestudio(painel):
    amostra = painel.cliente.get("/api/vozes/7de80535/amostra")

    assert amostra.headers["content-type"] == "audio/wav" and amostra.content.startswith(b"RIFF")


def test_voicestudio_fechado_vira_aviso_claro(painel):
    painel.voicestudio.ligado = False

    r = painel.cliente.get("/api/vozes")

    assert r.status_code == 503
    assert "Abra o VoiceStudio e espere" in r.json()["detail"]


def test_abrir_pasta_so_vale_dentro_do_estudio(painel):
    perfil = criar_perfil(painel)
    nicho = criar_nicho(painel, perfil).json()

    ok = painel.cliente.post("/api/sistema/abrir-pasta", json={"pasta": nicho["pasta"]})
    fora = painel.cliente.post("/api/sistema/abrir-pasta", json={"pasta": str(painel.raiz)})

    assert ok.status_code == 200 and ("abrir_pasta", Path(nicho["pasta"])) in painel.sistema.pedidos
    assert fora.status_code == 403


def test_abrir_pasta_nunca_abre_arquivo(painel):
    nicho = criar_nicho(painel, criar_perfil(painel)).json()

    r = painel.cliente.post("/api/sistema/abrir-pasta", json={"pasta": str(Path(nicho["pasta"]) / "nicho.json")})

    assert r.status_code == 404
    assert not any(p[0] == "abrir_pasta" for p in painel.sistema.pedidos)


def escolher(painel, pasta):
    painel.sistema.pasta_para_escolher = pasta
    painel.cliente.post("/api/sistema/escolher-pasta", json={})


def test_usar_uma_pasta_que_ja_existe_como_nicho_sem_mexer_no_que_tem_nela(painel):
    perfil = criar_perfil(painel)
    existente = painel.raiz / "Videos Dark Tavares" / "Nicho 2 - Roma em Mapas (Shorts)"
    (existente / "Vídeos").mkdir(parents=True)
    (existente / "anotacoes.md").write_text("minhas notas", encoding="utf-8")
    escolher(painel, existente)

    r = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(existente)})

    assert r.status_code == 201, r.text
    assert (r.json()["nome"], Path(r.json()["pasta"])) == ("Nicho 2 - Roma em Mapas (Shorts)", existente)
    assert (existente / "anotacoes.md").read_text(encoding="utf-8") == "minhas notas"
    assert (existente / "nicho.json").is_file() and (existente / "CONTEXTO.md").is_file()
    nichos = painel.cliente.get(f"/api/perfis/{perfil['id']}/estudio").json()["nichos"]
    assert [n["nome"] for n in nichos] == ["Nicho 2 - Roma em Mapas (Shorts)"]


def test_pasta_existente_com_nome_proprio_e_contexto_que_ja_tinha(painel):
    perfil = criar_perfil(painel)
    existente = painel.raiz / "Mapas"
    existente.mkdir()
    (existente / "CONTEXTO.md").write_text("# meu contexto", encoding="utf-8")
    escolher(painel, existente)

    r = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(existente), "nome": "História em mapas"})

    assert r.json()["nome"] == "História em mapas"
    assert (existente / "CONTEXTO.md").read_text(encoding="utf-8") == "# meu contexto"  # nunca sobrescreve


def test_a_mesma_pasta_nao_vira_dois_nichos(painel):
    perfil = criar_perfil(painel)
    existente = painel.raiz / "Mapas"
    existente.mkdir()
    escolher(painel, existente)
    painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(existente)})

    r = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(existente)})

    assert r.status_code == 409 and "já está no painel" in r.json()["detail"]


def test_pasta_existente_so_pela_janela_e_nunca_a_do_outro_perfil(painel):
    perfil = criar_perfil(painel)
    esposa = criar_perfil(painel, "Dini")
    solta = painel.raiz / "Solta"
    solta.mkdir()

    sem_janela = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(solta)})
    escolher(painel, Path(esposa["pasta_estudio"]))
    da_esposa = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": esposa["pasta_estudio"]})

    assert (sem_janela.status_code, da_esposa.status_code) == (403, 403)


def test_canal_novo_dentro_da_pasta_existente_segue_a_numeracao_dela(painel):
    perfil = criar_perfil(painel)
    existente = painel.raiz / "Mapas"
    (existente / "01 - Canal antigo").mkdir(parents=True)
    escolher(painel, existente)
    nicho = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(existente)}).json()

    canal = painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()

    assert Path(canal["pasta"]).name == "02 - Roma em Mapas"


@pytest.mark.parametrize("qual", ["estudio", "canal", "dentro_do_nicho_do_outro"])
def test_pasta_existente_nao_pode_ser_o_estudio_um_canal_nem_coisa_de_outro_perfil(painel, qual):
    perfil = criar_perfil(painel)
    esposa = criar_perfil(painel, "Dini")
    nicho = criar_nicho(painel, perfil).json()
    canal = painel.cliente.post(f"/api/nichos/{nicho['id']}/canais", json=CANAL).json()
    longe = painel.raiz / "Outro disco" / "Nicho da Dini"
    longe.mkdir(parents=True)
    escolher(painel, longe)
    nicho_dela = painel.cliente.post(f"/api/perfis/{esposa['id']}/nichos/existente", json={"pasta": str(longe)}).json()
    pasta = {"estudio": Path(perfil["pasta_estudio"]), "canal": Path(canal["pasta"]),
             "dentro_do_nicho_do_outro": Path(nicho_dela["pasta"]) / "subpasta"}[qual]
    pasta.mkdir(parents=True, exist_ok=True)
    escolher(painel, pasta)

    r = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(pasta)})

    assert r.status_code in (403, 409), r.text


def test_pasta_existente_com_nome_comprido_pede_um_nome(painel):
    perfil = criar_perfil(painel)
    comprida = painel.raiz / ("x" * 90)
    comprida.mkdir()
    escolher(painel, comprida)

    r = painel.cliente.post(f"/api/perfis/{perfil['id']}/nichos/existente", json={"pasta": str(comprida)})

    assert r.status_code == 422
