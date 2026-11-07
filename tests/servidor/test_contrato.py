"""Os tipos da tela saem do contrato da API: se a API mudar, a tela tem de ser atualizada."""
import json
from pathlib import Path

from servidor.openapi import DESTINO, esquema


def test_o_contrato_da_tela_esta_em_dia_com_a_api():
    salvo = json.loads(Path(DESTINO).read_text(encoding="utf-8"))

    assert salvo == esquema(), "Contrato desatualizado. Rode: .venv/bin/python -m servidor.openapi && pnpm --dir tela tipos"
