from types import SimpleNamespace
from unittest.mock import Mock
from servicio import logica
from gate2.servicio import RESPONDIDA, SIN_EVIDENCIA, REQUIERE_REVISION, REVISAR_CITAS, CONTEXTO_LISTO


def preparar(monkeypatch, estado, citas=(), fuentes=None):
    resultado = SimpleNamespace(estado=estado, respuesta="texto ficticio",
                                fuentes=fuentes or {}, citas_utilizadas=citas, trace_id="traza-demo")
    motor = Mock()
    motor.consultar.return_value = resultado
    monkeypatch.setenv("BOOKING_CORE_MODO", "offline")
    monkeypatch.setattr(logica, "_obtener_motor", lambda modo: motor)
    return motor


def test_publica_solo_fuentes_citadas_sin_repetir(monkeypatch):
    motor = preparar(monkeypatch, RESPONDIDA, (1, 1, 2), {1: "a", 2: "b", 3: "no citada"})
    r = logica.responder("q")
    assert r["fuentes"] == ["a", "b"]
    motor.consultar.assert_called_once_with("q")


def test_abstencion_no_publica_fuentes(monkeypatch):
    preparar(monkeypatch, SIN_EVIDENCIA, (1,), {1: "no publicar"})
    r = logica.responder("q")
    assert r["fuentes"] == []
    assert "No puedo confirmar el precio real" in r["respuesta"]
    assert logica.RECOMENDACION in r["respuesta"]


def test_contrato_respuesta(monkeypatch):
    for estado in (RESPONDIDA, SIN_EVIDENCIA, REQUIERE_REVISION, REVISAR_CITAS, CONTEXTO_LISTO):
        preparar(monkeypatch, estado, (1,), {1: "f"})
        r = logica.responder("q")
        assert set(r) == {"estado", "respuesta", "fuentes", "trace_id", "modo"}
        assert all(isinstance(r[k], str) and r[k] for k in ("estado", "respuesta", "trace_id", "modo"))
        assert isinstance(r["fuentes"], list) and all(isinstance(f, str) for f in r["fuentes"])
        assert r["fuentes"] == [] if estado != RESPONDIDA else bool(r["fuentes"])
