"""Pruebas B38/L1: configuracion diferida y salud sin llamadas externas."""
import pytest
from fastapi.testclient import TestClient

from servicio import config
from servicio.main import app


@pytest.fixture
def limpio(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENTORNO", raising=False)
    monkeypatch.setenv("BOOKING_CORE_MODO", "offline")


def test_sin_clave(limpio):
    assert not config.modelo_configurado()
    with pytest.raises(config.ConfiguracionIncompleta, match="GEMINI_API_KEY"):
        config.clave_modelo()
    with TestClient(app) as cliente:
        r = cliente.get("/salud")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok", "entorno": "desarrollo", "modelo": "sin clave", "modelo_activo": "simulado"}


def test_clave_falsa_no_revelada(limpio, monkeypatch):
    falsa = "clave-" + "falsa-b38"
    monkeypatch.setenv("GEMINI_API_KEY", falsa)
    monkeypatch.setenv("ENTORNO", "produccion")
    assert config.clave_modelo() == falsa
    with TestClient(app) as cliente:
        r = cliente.get("/salud")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok", "entorno": "produccion", "modelo": "configurado", "modelo_activo": "simulado"}
    assert falsa not in r.text


def test_entorno_invalido(limpio, monkeypatch):
    monkeypatch.setenv("ENTORNO", "otro")
    with pytest.raises(config.ConfiguracionIncompleta):
        config.entorno()
