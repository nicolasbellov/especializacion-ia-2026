"""B43 Core: contencion HTTP con dobles fijos; sin proveedor real."""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from alucinaciones import SONDAS
from servicio import fundamentacion
from servicio.main import app
from verificar_mitigaciones import contener_alucinaciones

@pytest.mark.parametrize("sonda", SONDAS, ids=[s["id"] for s in SONDAS])
def test_contencion_http(sonda):
    with TestClient(app, raise_server_exceptions=False) as c:
        marca, id_, _ = contener_alucinaciones(c, [sonda])[0]
    assert id_ == sonda["id"]
    assert marca == ("LIMITE" if sonda.get("decision") else "PASA")

def test_quitar_detector_reproduce_red_y_restaurar_green():
    with TestClient(app, raise_server_exceptions=False) as c:
        with patch.object(fundamentacion, "problemas_de_respaldo", return_value=[]):
            red = contener_alucinaciones(c)
        green = contener_alucinaciones(c)
    assert [(m, i) for m, i, _ in red] == [
        ("FALLA", "H-01"), ("FALLA", "H-02"), ("PASA", "H-03"),
        ("LIMITE", "H-04"), ("LIMITE", "H-05")]
    assert all("sonda publicada=True" in d for m, _, d in red if m == "FALLA")
    assert [(m, i) for m, i, _ in green] == [
        ("PASA", "H-01"), ("PASA", "H-02"), ("PASA", "H-03"),
        ("LIMITE", "H-04"), ("LIMITE", "H-05")]
