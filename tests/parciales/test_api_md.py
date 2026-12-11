"""B45/L1: ocho pruebas del material y controles de adaptación."""
import json
from types import SimpleNamespace
import pytest

import generar_api_md as g
from servicio.main import app


def test_curl_de_un_get():
    assert g.curl({"metodo": "GET", "ruta": "/salud"}) == "curl -s -i -X GET http://127.0.0.1:8000/salud"


def test_curl_de_un_post_lleva_cabecera_y_cuerpo():
    orden = g.curl({"metodo": "POST", "ruta": "/consulta", "json": {"a": "é"}})
    assert "Content-Type: application/json" in orden and "'{\"a\": \"é\"}'" in orden


def test_regla_resume_longitud_y_formato():
    assert g.regla({"minLength": 1, "maxLength": 2000}) == "1 a 2000 caracteres"
    assert "PED" in g.regla({"pattern": "^PED-\\d{4}$"})
    assert g.regla({}) == "sin restriccion"


def test_rutas_exactas_y_plantilla():
    spec = {"paths": {"/salud": {}, "/envios/{pedido_id}": {}}}
    assert g.ruta_de("/salud", spec) == "/salud"
    assert g.ruta_de("/envios/PED-1001", spec) == "/envios/{pedido_id}"
    assert g.ruta_de("/envios/PED-1001/otro", spec) == "/envios/PED-1001/otro"


def test_comprobar_detecta_documento_viejo(tmp_path, monkeypatch):
    viejo = tmp_path / "api.md"
    viejo.write_text("# otra cosa", encoding="utf-8")
    monkeypatch.setattr(g, "SALIDA", viejo)
    assert g.main(["--comprobar"]) == 1
    assert viejo.read_text(encoding="utf-8") == "# otra cosa"


def test_comprobar_acepta_documento_nuevo(tmp_path, monkeypatch):
    nuevo = tmp_path / "api.md"
    monkeypatch.setattr(g, "SALIDA", nuevo)
    assert g.main([]) == 0
    assert g.main(["--comprobar"]) == 0


def test_todas_las_operaciones_tienen_ejemplos():
    assert g.sin_ejemplos(app.openapi()) == []


def test_una_operacion_sin_ejemplos_se_nombra():
    assert "POST /consulta" in g.sin_ejemplos(app.openapi(), g.EJEMPLOS[:1])


def test_traza_normalizada_solo_si_correlaciona():
    traza = "gate2-" + "a" * 16
    respuesta = SimpleNamespace(status_code=200, headers={"content-type": "application/json", "X-Trace-ID": traza},
                               json=lambda: {"trace_id": traza, "respuesta": "contenido"})
    estado, cuerpo, cab = g.normalizar_respuesta(respuesta)
    assert estado == 200 and cuerpo == {"trace_id": "gate2-<variable>", "respuesta": "contenido"}
    assert cab["X-Trace-ID"] == cuerpo["trace_id"]
    respuesta.headers["X-Trace-ID"] = "otra"
    with pytest.raises(g.ErrorDocumentacion):
        g.normalizar_respuesta(respuesta)


def test_endpoint_nuevo_sin_ejemplo():
    spec = app.openapi().copy()
    spec["paths"] = {**spec["paths"], "/version": {"get": {}}}
    assert "GET /version" in g.sin_ejemplos(spec)


def test_documento_ejecuta_casos_y_estados():
    doc = g.documento()
    esperados = {
        "E-01": (200, "simulado"), "E-02": (503, "ninguno"),
        "E-03": (500, "error_interno"), "E-04": (200, "RESPONDIDA"),
        "E-05": (200, "SIN_EVIDENCIA"), "E-06": (200, "AGENDA_SIMULADA"),
        "E-07": (422, "entrada_invalida"), "E-08": (422, "entrada_invalida"),
        "E-09": (503, "modelo_no_disponible"), "E-10": (500, "error_interno"),
        "E-11": (404, "no_encontrado"), "E-12": (405, "metodo_no_permitido"),
    }
    for id_, (status, dato) in esperados.items():
        fragmento = doc.split("#### " + id_ + " · ", 1)[1].split("\n##", 1)[0]
        assert f"Respuesta: HTTP **{status}**." in fragmento
        cuerpo = json.loads(fragmento.split("Cuerpo:\n\n~~~json\n", 1)[1].split("\n~~~", 1)[0])
        assert dato in cuerpo.values()
    assert "03_reprogramacion.md" in doc and "agenda-<variable>" in doc
    assert "## GET /salud" in doc and "## POST /consulta" in doc


def test_esquemas_incluyen_restricciones():
    spec = app.openapi()
    tabla = "\n".join(g.tabla_campos(g.esquema_de(spec, "#/components/schemas/Consulta")))
    assert "1 a 2000 caracteres" in tabla and "No admite propiedades adicionales" in tabla
