"""A tela compila e os tipos dela estão em dia com o contrato da API (precisa do pnpm)."""
import shutil
import subprocess
from pathlib import Path

import pytest

TELA = Path(__file__).resolve().parents[2] / "tela"
pytestmark = [pytest.mark.lento, pytest.mark.skipif(not shutil.which("pnpm"), reason="pnpm não instalado")]


def pnpm(*args):
    # o caminho completo: no Windows o pnpm é um .cmd, que o subprocess não acha só pelo nome
    return subprocess.run([shutil.which("pnpm"), "--dir", str(TELA), *args], capture_output=True, text=True, encoding="utf-8")


def test_os_tipos_da_tela_saem_do_contrato_atual(tmp_path):
    gerado = tmp_path / "schema.d.ts"

    r = pnpm("exec", "openapi-typescript", "src/api/openapi.json", "--default-non-nullable", "false", "-o", str(gerado))

    assert r.returncode == 0, r.stderr
    assert gerado.read_text(encoding="utf-8") == (TELA / "src" / "api" / "schema.d.ts").read_text(encoding="utf-8"), \
        "Tipos desatualizados. Rode: pnpm --dir tela tipos"


def test_a_tela_passa_na_checagem_de_tipos():
    r = pnpm("typecheck")

    assert r.returncode == 0, r.stdout[-2000:]
