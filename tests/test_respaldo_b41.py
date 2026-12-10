"""B41/L2: selección y contrato de la cadena; sin red."""
from unittest.mock import Mock
import pytest
from fastapi.testclient import TestClient
from servicio import respaldo, logica
from servicio.main import app
from escenarios import ESCENARIOS_ENTREGA, CA12
from ejecutar_escenarios import evaluar, escenarios_respaldo


@pytest.fixture
def limpio(monkeypatch, tmp_path):
    monkeypatch.setenv("BOOKING_CORE_MODO", "offline")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("PERMITIR_RESPALDO", raising=False)
    monkeypatch.setenv("ENTORNO", "desarrollo")
    monkeypatch.setattr(logica, "INDICE", tmp_path)
    monkeypatch.setattr(logica, "_motores", {})
    return tmp_path


@pytest.mark.parametrize("permiso", ["0", "1"])
def test_offline_no_es_respaldo(limpio, monkeypatch, permiso):
    monkeypatch.setenv("PERMITIR_RESPALDO", permiso)
    assert respaldo.elegir_modelo("offline", limpio) == ("simulado", None)


@pytest.mark.parametrize("permiso", ["0", "true", ""])
def test_real_sin_permiso_falla(limpio, monkeypatch, permiso):
    monkeypatch.setenv("PERMITIR_RESPALDO", permiso)
    with pytest.raises(respaldo.ModeloNoDisponible, match="falta la clave"):
        respaldo.elegir_modelo("real", limpio)


def test_respaldo_no_produccion(limpio, monkeypatch):
    monkeypatch.setenv("PERMITIR_RESPALDO", "1")
    monkeypatch.setenv("ENTORNO", "produccion")
    with pytest.raises(respaldo.ModeloNoDisponible):
        respaldo.elegir_modelo("real", limpio)


def test_real_prerrequisitos_y_preferencia(limpio, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "ficticia")
    monkeypatch.setenv("PERMITIR_RESPALDO", "1")
    assert respaldo.elegir_modelo("real", limpio)[0] == "respaldo"
    for nombre in ("chroma.sqlite3", "manifiesto_b24_l3.json"):
        (limpio / nombre).touch()
    assert respaldo.elegir_modelo("real", limpio) == ("real", None)
    (limpio / "actualizacion_gate2_pendiente").touch()
    assert respaldo.elegir_modelo("real", limpio)[0] == "respaldo"


@pytest.mark.parametrize("modo,permiso,activo", [("offline", "0", "simulado"), ("real", "1", "respaldo")])
def test_contrato_http_simulado_y_respaldo(limpio, monkeypatch, modo, permiso, activo):
    monkeypatch.setenv("BOOKING_CORE_MODO", modo)
    monkeypatch.setenv("PERMITIR_RESPALDO", permiso)
    with TestClient(app) as c:
        assert c.get("/salud").json()["modelo_activo"] == activo
        casos = [*ESCENARIOS_ENTREGA, CA12]
        if activo == "respaldo":
            casos = escenarios_respaldo(casos)
        for e in casos:
            r = c.post("/consulta", json={"pregunta": e["pregunta"]})
            assert evaluar(e, r)[0] == [], e["id"]
    assert "real" not in logica._motores


def test_503_visible_y_422_preservado(limpio, monkeypatch):
    monkeypatch.setenv("BOOKING_CORE_MODO", "real")
    espia = Mock(side_effect=AssertionError("No inicializar motor"))
    monkeypatch.setattr(logica, "_obtener_motor", espia)
    with TestClient(app) as c:
        r = c.get("/salud")
        assert r.status_code == 503 and r.json()["modelo_activo"] == "ninguno"
        for e in ESCENARIOS_ENTREGA:
            r = c.post("/consulta", json={"pregunta": e["pregunta"]})
            assert r.status_code == (422 if e["estado"] == 422 else 503)
            if r.status_code == 503:
                assert r.json()["codigo"] == "modelo_no_disponible"
    espia.assert_not_called()
