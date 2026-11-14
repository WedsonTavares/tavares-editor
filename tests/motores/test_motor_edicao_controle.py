"""Tarefa 104: a rede de segurança do motor de edição para o Material dinâmico. Pedido do Wedson (14/11): "não mexa em
nada que já foi feito". O mesmo roteiro de edição, montado pelo motor de agora e pelo motor de antes (o commit
REFERENCIA, tirado do Git), sai com os mesmos quadros e o mesmo som. Os campos novos são opcionais: o roteiro que não
usa nenhum deles monta igual."""
import json
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest

from tests.motores.conftest import MOTOR_EDICAO, rodar

pytestmark = pytest.mark.lento
REFERENCIA = "cffa96e"  # tarefa 100, o último commit antes do Material dinâmico: o que o meu material monta hoje


@pytest.fixture(scope="module")
def motor_de_antes():
    """O motor do commit REFERENCIA, ao lado do motor de agora (as fontes e o servidor são os mesmos), apagado no fim."""
    texto = subprocess.run(["git", "show", f"{REFERENCIA}:motores/edicao/editar_material.py"], cwd=MOTOR_EDICAO.parents[2],
                           capture_output=True, check=True).stdout
    destino = MOTOR_EDICAO.parent / f"_controle_{uuid.uuid4().hex[:8]}.py"
    destino.write_bytes(texto)
    yield destino
    destino.unlink(missing_ok=True)


def impressao(video: Path, ambiente) -> tuple[str, str]:
    """O resumo de cada quadro e o do som, decodificados (o que a pessoa vê e ouve)."""
    def md5(*args):
        return subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), *args, "-"], env=ambiente, capture_output=True,
                              text=True, check=True).stdout
    quadros = "\n".join(linha.split(",")[-1] for linha in md5("-map", "0:v", "-f", "framemd5").splitlines()
                        if linha and not linha.startswith("#"))
    return quadros, md5("-map", "0:a", "-f", "md5")


def montar(motor: Path, pasta: Path, ambiente, *args) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    r = rodar(motor, [pasta, *args], ambiente)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return pasta


@pytest.mark.parametrize("formato", ["vertical", "longo"])
def test_o_roteiro_do_teste_monta_igual_ao_motor_de_antes(tmp_path, ambiente, motor_de_antes, formato):
    agora = montar(MOTOR_EDICAO, tmp_path / "agora", ambiente, "--teste", "--formato", formato)
    antes = montar(motor_de_antes, tmp_path / "antes", ambiente, "--teste", "--formato", formato)

    assert impressao(agora / "_teste" / "teste_edicao.mp4", ambiente) == impressao(antes / "_teste" / "teste_edicao.mp4", ambiente)


def test_um_roteiro_com_tudo_o_que_o_meu_material_faz_hoje_monta_igual(tmp_path, ambiente, motor_de_antes):
    """A cena em tela cheia, o vídeo de apoio, o enquadramento no centro, a legenda pedida, o trecho só de áudio e a
    prévia rápida."""
    base = montar(MOTOR_EDICAO, tmp_path / "base", ambiente, "--teste", "--formato", "longo", "--rapido") / "_teste"
    roteiro = {
        "titulo": "Controle", "formato": "vertical", "arquivo_saida": "controle.mp4",
        "legenda": {"destaque": "#22CC55", "palavras_por_vez": 1, "altura": 0.3},
        "musica": {"arquivo": "musicas/trilha.wav", "volume": 0.1},
        "trechos": [
            {"id": "T01", "arquivo": "gravacoes/fala.mp4", "inicio": 0.0, "fim": 2.0, "enquadramento": "centro",
             "apoio": [{"arquivo": "gravacoes/fala.mp4", "inicio": 3.0, "em": 0.2, "dur": 1.2, "layout": "tela-cheia"}]},
            {"id": "T02", "arquivo": "gravacoes/fala.mp4", "inicio": 2.0, "fim": 4.0, "legenda": False,
             "zoom": [{"em": 0.3, "dur": 1.0, "escala": 1.3}],
             "apoio": [{"arquivo": "fotos/coliseu.jpg", "em": 0.5, "dur": 1.0, "layout": "cima"}]},
            {"id": "T03", "arquivo": "musicas/trilha.wav", "inicio": 1.0, "fim": 2.5,
             "apoio": [{"arquivo": "fotos/coliseu.jpg", "em": 0.0, "dur": 1.5, "layout": "tela-cheia"}]},
        ]}
    for nome in ("agora", "antes"):
        pasta = tmp_path / nome
        shutil.copytree(base / "material", pasta / "material")
        (pasta / "roteiro-de-edicao.json").write_text(json.dumps(roteiro, ensure_ascii=False), encoding="utf-8")
    for motor, nome in ((MOTOR_EDICAO, "agora"), (motor_de_antes, "antes")):
        montar(motor, tmp_path / nome, ambiente, "--cpu")
        montar(motor, tmp_path / nome, ambiente, "--cpu", "--rapido")

    for saida in ("controle.mp4", "controle_rapido.mp4"):
        assert impressao(tmp_path / "agora" / saida, ambiente) == impressao(tmp_path / "antes" / saida, ambiente), saida
