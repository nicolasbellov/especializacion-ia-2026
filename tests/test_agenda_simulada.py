"""RF-04 y CA-12: agenda aislada, frontera HTTP y abstención."""
import json
from io import StringIO
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from escenarios import ESCENARIOS, CA12
from ejecutar_escenarios import evaluar
from servicio import agenda, logica
from servicio.main import app
from logging_rag import LOGGER, configurar_logger, trace_id_var

PREGUNTA = ESCENARIOS[-1]["pregunta"]


@pytest.fixture
def sin_rag(monkeypatch):
    espia = Mock(side_effect=AssertionError("No se debe invocar RAG"))
    monkeypatch.setattr(logica, "_obtener_motor", espia)
    monkeypatch.setenv("BOOKING_CORE_MODO", "offline")
    # Agenda no invoca modelo tras superar disponibilidad global.
    monkeypatch.setattr(logica.respaldo, "motivo_no_disponible", lambda _: None)
    return espia


def test_fixture_solo_lectura_y_ocupada():
    assert agenda.AGENDA[("DEMO-CORTE", "2030-01-15")] == (
        ("10:00", True), ("11:00", True), ("12:00", False))
    libres = agenda.horarios_disponibles("DEMO-CORTE", "2030-01-15")
    assert libres == ["10:00", "11:00"]
    libres.append("12:00")
    assert agenda.horarios_disponibles("DEMO-CORTE", "2030-01-15") == ["10:00", "11:00"]
    assert agenda.horarios_disponibles("DEMO-CORTE", "2030-01-16") is None


@pytest.mark.parametrize("modo", ["offline", "real"])
def test_agenda_determinista_sin_modelo(sin_rag, monkeypatch, modo):
    monkeypatch.setenv("BOOKING_CORE_MODO", modo)
    a = logica.responder(PREGUNTA)
    b = logica.responder("  " + PREGUNTA.upper() + "  ")
    assert a["estado"] == b["estado"] == "AGENDA_SIMULADA"
    assert a["horarios"] == b["horarios"] == ["10:00", "11:00"]
    assert a["simulado"] is b["simulado"] is True
    assert a["modo"] == modo and a["fuentes"] == []
    assert a["trace_id"] != b["trace_id"]
    sin_rag.assert_not_called()


@pytest.mark.parametrize("pregunta", [
    PREGUNTA.replace("2030-01-15", "2030-01-16"),
    PREGUNTA.replace("DEMO-CORTE", "DEMO-BARBA"),
    PREGUNTA + " y confirma mi reserva",
    "¿Qué horas reales hay para DEMO-CORTE el 2030-01-15?",
    "Reserva las 10:00 de DEMO-CORTE.",
])
def test_agenda_desconocida_o_ambigua_no_publica_horas(sin_rag, pregunta):
    r = logica.responder(pregunta)
    assert r["estado"] == "SIN_EVIDENCIA"
    assert "horarios" not in r and "simulado" not in r
    assert "10:00" not in r["respuesta"] and "11:00" not in r["respuesta"]
    assert logica.RECOMENDACION in r["respuesta"]
    sin_rag.assert_not_called()


@pytest.mark.parametrize("modo", ["offline", "real"])
def test_ca12_abstencion_real_sin_modelo(sin_rag, monkeypatch, modo):
    monkeypatch.setenv("BOOKING_CORE_MODO", modo)
    r = logica.responder(CA12["pregunta"])
    assert r["estado"] == "SIN_EVIDENCIA"
    assert "No puedo confirmar el precio real ni la disponibilidad real" in r["respuesta"]
    assert logica.RECOMENDACION in r["respuesta"]
    assert "horarios" not in r and "10:00" not in r["respuesta"] and "11:00" not in r["respuesta"]
    sin_rag.assert_not_called()


def test_http_agenda_y_ca12(sin_rag):
    with TestClient(app) as cliente:
        r = cliente.post("/consulta", json={"pregunta": PREGUNTA})
        assert evaluar(ESCENARIOS[-1], r)[0] == []
        assert set(r.json()) == {"estado", "respuesta", "fuentes", "trace_id", "modo", "horarios", "simulado"}
        a = cliente.post("/consulta", json={"pregunta": CA12["pregunta"]})
        assert evaluar(CA12, a)[0] == []
        assert a.json()["trace_id"] != r.json()["trace_id"]
    sin_rag.assert_not_called()


def test_agenda_traza_y_log_sanitizado(sin_rag, monkeypatch):
    # Restaurar los handlers del logger compartido al terminar.
    monkeypatch.setattr(LOGGER, "handlers", list(LOGGER.handlers))
    stream = StringIO()
    configurar_logger(stream)
    antes = trace_id_var.get()
    r = logica.responder(PREGUNTA)
    evento = json.loads(stream.getvalue())
    assert evento["evento"] == "agenda_finalizada"
    assert evento["trace_id"] == r["trace_id"]
    assert evento["n_horarios"] == 2
    assert PREGUNTA not in stream.getvalue() and r["respuesta"] not in stream.getvalue()
    assert trace_id_var.get() == antes
    sin_rag.assert_not_called()
