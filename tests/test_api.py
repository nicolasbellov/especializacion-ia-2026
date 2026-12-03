"""Core U3.2: misma matriz y mismo oraculo que el cliente externo."""
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from casos import CASOS, ejecutar_caso


@pytest.fixture(scope="module")
def cliente():
    with patch.dict(os.environ, {"BOOKING_CORE_MODO": "offline",
                                 "PYTHON_DOTENV_DISABLED": "1"}):
        from servicio.main import app

        objetivo = app
        # Solo para el proceso hijo del control negativo; no cambia la API real.
        if os.getenv("B36_MUTACION_INTERNA") == "1":
            from regresion_http import app_mutada
            objetivo = app_mutada(app)
        with TestClient(objetivo, raise_server_exceptions=False) as c:
            yield c


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(cliente, caso):
    ok, estado, _ = ejecutar_caso(cliente, caso)
    # No imprimir el cuerpo de respuesta si una prueba falla.
    assert ok, f"{caso['id']}: esperado HTTP {caso['estado']} y contrato, obtenido HTTP {estado}"
