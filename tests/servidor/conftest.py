"""Fixtures do servidor. O apoio (falsos, montar, cliente) fica em apoio.py."""
import pytest

from tests.servidor.apoio import Painel, cliente, montar


@pytest.fixture
def painel(tmp_path):
    app, sistema, desligou = montar(tmp_path)
    with cliente(app) as c:
        yield Painel(c, sistema, app.state.voicestudio_falso, app.state.claude_falso, desligou, tmp_path / "dados", tmp_path)
