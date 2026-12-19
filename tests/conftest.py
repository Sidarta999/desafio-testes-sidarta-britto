"""Fixtures compartilhadas da suíte automatizada da RotaCerta API."""
import pytest
from fastapi.testclient import TestClient

from app import relogio, repositorio
from app.main import app
from tests.helpers import DATA_BASE_UTC, HOJE_BASE


@pytest.fixture
def client():
    """Cliente HTTP em processo, com o repositório vazio a cada teste."""
    repositorio.limpar()
    with TestClient(app) as c:
        yield c
    repositorio.limpar()


@pytest.fixture
def relogio_fixo(monkeypatch):
    """Fixa o relógio da aplicação em 2026-06-10 15:00 UTC (12:00 America/Recife)."""
    monkeypatch.setattr(relogio, "agora_utc", lambda: DATA_BASE_UTC)
    return HOJE_BASE
