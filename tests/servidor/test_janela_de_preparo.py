"""12/11, pedido do Wedson: "na hora de atualizar [...] ao abrir de novo, ele começa a carregar o terminal. Poderia colocar
uma telinha de atualização mais moderninha, uma barrinha verde de carregamento, como padrão que é, só para não ficar o prompt
aparecendo". A abertura depois de um Atualizar mostra uma janela com a barra do Windows e o passo de agora; a saída do pip e
do pnpm vai para um arquivo."""
import queue
import sys
import threading
from pathlib import Path

from servidor import janela_de_preparo as jp
from servidor.instalador import EstadoDoPainel, Instalador


def painel_em_dia(tmp_path: Path) -> EstadoDoPainel:
    raiz = tmp_path / "Tavares Editor"
    (raiz / "tela" / "src").mkdir(parents=True)
    (raiz / "tela" / "src" / "App.tsx").write_text("export {}", encoding="utf-8")
    (raiz / "tela" / "dist").mkdir()
    (raiz / "tela" / "dist" / "index.html").write_text("<html>", encoding="utf-8")
    (raiz / "pyproject.toml").write_text('[project]\nname = "tavares-editor"\n', encoding="utf-8")
    estado = EstadoDoPainel(raiz)
    estado.python.parent.mkdir(parents=True)
    estado.python.write_text("", encoding="utf-8")
    estado.marcar_ambiente()
    estado.marcar_tela()
    return estado


def test_o_plano_tem_so_o_que_a_versao_nova_mudou(tmp_path):
    estado = painel_em_dia(tmp_path)
    assert jp.plano(estado) == []

    (estado.raiz / "tela" / "src" / "App.tsx").write_text("export const nova = 1", encoding="utf-8")
    assert jp.plano(estado) == ["install", "build"]

    (estado.raiz / "pyproject.toml").write_text('[project]\nname = "tavares-editor"\ndependencies = ["rich"]\n', encoding="utf-8")
    assert jp.plano(estado) == ["pip", "install", "build"]


def test_a_barra_anda_sempre_sem_passar_do_passo_e_pula_quando_ele_termina():
    barra = jp.Barra(["pip", "install", "build"])
    assert barra.valor(0) == 0

    barra.comecar(0, agora=100)
    no_pip = [barra.valor(100 + s) for s in (1, 10, 60, 600, 6000)]
    assert no_pip == sorted(no_pip) and len(set(no_pip)) == len(no_pip)  # nunca para
    assert no_pip[-1] < barra.inicios[1]  # nem com o pip demorando muito ela entra na parte do passo seguinte

    barra.comecar(1, agora=200)
    assert barra.valor(200) == barra.inicios[1] > no_pip[-1] - 0.1
    barra.comecar(2, agora=300)
    assert barra.valor(10_000) < 1  # 100% só quando tudo terminou


def test_a_saida_dos_programas_vai_para_o_arquivo_e_cada_comando_avisa_o_passo(tmp_path):
    log, passos = tmp_path / "ultima-preparacao.log", []
    executar = jp.ExecutorComRegistro(log, passos.append)

    ok = executar([sys.executable, "-c", "print('baixando 3 pacotes')"], tmp_path)
    falhou = executar([sys.executable, "-c", "import sys; sys.exit('deu erro')"], tmp_path)
    sem_programa = executar([str(tmp_path / "nao-existe.exe")], tmp_path)

    assert (ok, falhou, sem_programa) == (0, 1, 1)
    assert passos == [0, 1, 2]
    texto = log.read_text(encoding="utf-8", errors="replace")
    assert "baixando 3 pacotes" in texto and "deu erro" in texto and "nao-existe.exe" in texto


def instalador_de_teste(tmp_path):
    return lambda raiz, **k: Instalador(raiz, area_de_trabalho=tmp_path, criar_atalho=lambda *a: None, **k)


def test_sem_nada_a_preparar_o_painel_abre_direto_sem_janela(tmp_path):
    estado = painel_em_dia(tmp_path)

    def janela(*_):
        raise AssertionError("a janela não deveria abrir")

    assert jp.preparar_com_janela(estado.raiz, instalador_de_teste(tmp_path), janela) == 0


def test_com_algo_a_preparar_a_janela_acompanha_os_passos_ate_o_fim(tmp_path, monkeypatch):
    estado = painel_em_dia(tmp_path)
    (estado.raiz / "pyproject.toml").write_text('[project]\nname = "tavares-editor"\ndependencies = ["rich"]\n', encoding="utf-8")
    rodados = []
    monkeypatch.setattr(jp.ExecutorComRegistro, "rodar", lambda self, comando, pasta: rodados.append(comando) or 0)
    vistos: list[tuple] = []

    def janela(passos, fila: queue.Queue, log, mensagens):
        while (m := fila.get(timeout=30))[0] != "fim":
            vistos.append(m)
        assert threading.current_thread() is threading.main_thread()  # o tkinter só roda na linha principal
        return m[1]

    assert jp.preparar_com_janela(estado.raiz, instalador_de_teste(tmp_path), janela) == 0
    assert vistos == [("passo", 0)] and "pip" in rodados[0]
    assert not estado.precisa_ambiente()  # o carimbo foi gravado: a próxima abertura vai direto
