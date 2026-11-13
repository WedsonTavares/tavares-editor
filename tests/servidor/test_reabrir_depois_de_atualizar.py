"""13/11, pedido do Wedson: "sempre que atualizar, abra de novo sozinho; hoje tenho que fazer manualmente a abertura do editor
sempre que atualizo". Depois de aplicar a atualização, o painel fecha e abre de novo pelo ABRIR_PAINEL.bat, o mesmo caminho
do atalho (que prepara a tela e as bibliotecas novas com a barra verde). Nunca com etapa rodando: a regra de 12/11 é não
derrubar nada enquanto alguma coisa está sendo feita."""
import subprocess
import sys
import time

from servidor import reabrir
from tests.servidor.apoio import ClaudeFalso, cliente, montar
from tests.servidor.test_fila_e_roteiro import criar_canal, criar_video, esperar, rodar_roteiro


def test_reiniciar_pausa_a_fila_chama_a_reabertura_e_fecha(tmp_path):
    app, sistema, desligou = montar(tmp_path)
    with cliente(app) as c:
        r = c.post("/api/sistema/reiniciar")
        assert r.status_code == 200, r.text
        assert desligou.wait(3)
        assert c.get("/api/fila").json()["pausada"] is True

    pedido = next(p for p in sistema.pedidos if p[0] == "reabrir_o_painel")
    assert pedido[1].name and isinstance(pedido[2], int)  # a pasta do painel e o processo que tem de sair antes


def test_com_etapa_rodando_nao_reinicia(tmp_path):
    claude = ClaudeFalso(cenarios=["lento"])
    app, sistema, desligou = montar(tmp_path, claude=claude)
    with cliente(app) as c:
        video = criar_video(c, criar_canal(c, tmp_path))
        rodar_roteiro(c, video)
        esperar(c, video, 6, "rodando")

        r = c.post("/api/sistema/reiniciar")
        claude.liberar.set()

    assert r.status_code == 409 and "Roteiro" in r.json()["detail"]
    assert not any(p[0] == "reabrir_o_painel" for p in sistema.pedidos)
    assert not desligou.is_set()


def test_o_ajudante_espera_o_painel_antigo_sair_e_so_entao_abre(tmp_path):
    antigo = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1.5)"])
    abriu = []
    inicio = time.monotonic()

    reabrir.esperar_e_abrir(antigo.pid, porta=0, raiz=tmp_path, abrir=lambda raiz: abriu.append(time.monotonic()))

    assert abriu and abriu[0] - inicio >= 1.0  # só depois de o painel antigo fechar
    assert antigo.poll() is not None
