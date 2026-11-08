"""Grava o contrato da API (OpenAPI) para a tela gerar os tipos TypeScript.

    python -m servidor.openapi && pnpm --dir tela tipos
"""
import json
import tempfile
from pathlib import Path

from servidor.app import Config, criar_app

DESTINO = Path(__file__).resolve().parents[1] / "tela" / "src" / "api" / "openapi.json"


def esquema() -> dict:
    with tempfile.TemporaryDirectory() as dados:
        from servidor.sistema import SistemaDoComputador  # criar não abre nada: só os métodos fazem algo
        app = criar_app(Config(pasta_dados=Path(dados), token="-", porta=0), sistema=SistemaDoComputador(),
                        ao_desligar=lambda: None)
        return app.openapi()


if __name__ == "__main__":
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(esquema(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Contrato gravado em {DESTINO}")
