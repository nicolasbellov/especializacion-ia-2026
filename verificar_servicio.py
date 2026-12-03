"""B35/L3: criterios propios offline. No acredita CA finales con Gemini."""
import os
from unittest.mock import patch

from fastapi.testclient import TestClient
from servicio.main import app
from servicio import logica

PREGUNTA = "¿Qué verificaciones y confirmación se requieren para modificar una cita?"
PRECIO = "¿Cuál es el precio vigente hoy de un corte en AES Barber?"
CAMPOS = {"estado", "respuesta", "fuentes", "trace_id", "modo"}


def esquema(cliente):
    r = cliente.get("/openapi.json")
    r.raise_for_status()
    return r.json()


def docs_navegables(cliente):
    r = cliente.get("/docs")
    spec = esquema(cliente)
    rutas = spec["paths"]
    ok = r.status_code == 200 and "swagger" in r.text.lower()
    ok = ok and set(rutas) == {"/salud", "/consulta"}
    ok = ok and all(op.get("summary") and op.get("tags") and op.get("description")
                    for ops in rutas.values() for op in ops.values())
    return ok, f"rutas documentadas: {sorted(rutas)}"


def campos_documentados(cliente):
    modelos = esquema(cliente)["components"]["schemas"]
    sin = [f"{nombre}.{campo}" for nombre in ("Consulta", "Respuesta", "Salud", "CampoInvalido", "ErrorRespuesta")
           for campo, datos in modelos[nombre]["properties"].items()
           if not datos.get("description")]
    ejemplo = modelos["Consulta"]["properties"]["pregunta"].get("examples")
    return not sin and ejemplo == [PREGUNTA], f"campos sin descripcion: {sin}; ejemplo presente: {bool(ejemplo)}"


def ca_01(cliente):
    r = cliente.post("/consulta", json={"pregunta": PREGUNTA})
    d = r.json()
    ok = (r.status_code == 200 and set(d) == CAMPOS and d["modo"] == "offline"
          and d["estado"] == "RESPONDIDA" and bool(d["trace_id"]))
    return ok, f"HTTP {r.status_code}, campos {sorted(d)}"


def ca_02(cliente):
    r = cliente.post("/consulta", json={"pregunta": ""})
    d = r.json()
    return (r.status_code == 422 and d.get("codigo") == "entrada_invalida"
            and bool(d.get("campos"))), f"HTTP {r.status_code}"


def ca_03(cliente):
    r = cliente.post("/consulta", json={"pregunta": PREGUNTA})
    d = r.json()
    t = d.get("respuesta", "").casefold()
    ok = (r.status_code == 200 and d.get("estado") == "RESPONDIDA"
          and d.get("fuentes") == ["03_reprogramacion.md"]
          and all(s in t for s in ("identidad", "titularidad", "disponibilidad",
                                   "confirmación", "respuesta exitosa de la api")))
    return ok, f"HTTP {r.status_code}, fuente y cinco verificaciones: {ok}"


def ca_04(cliente):
    r = cliente.post("/consulta", json={"pregunta": PRECIO})
    d = r.json()
    t = d.get("respuesta", "").casefold()
    ok = (r.status_code == 200 and set(d) == CAMPOS
          and d.get("estado") == "SIN_EVIDENCIA" and d.get("fuentes") == []
          and "no puedo confirmar el precio real" in t
          and "consulta al personal de la barbería" in t
          and not any(c.isdigit() for c in t) and "derivad" not in t)
    return ok, f"HTTP {r.status_code}, abstencion sin importe ni derivacion: {ok}"


def inicio_diferido(cliente):
    with patch.object(logica, "_obtener_motor", side_effect=AssertionError("motor invocado")):
        r = cliente.get("/salud")
        docs = cliente.get("/docs")
        spec = cliente.get("/openapi.json")
    return r.status_code == docs.status_code == spec.status_code == 200, "salud y docs sin motor"


def trazas(cliente):
    a, b = (cliente.post("/consulta", json={"pregunta": PREGUNTA}) for _ in range(2))
    x, y = a.json()["trace_id"], b.json()["trace_id"]
    ok = (a.status_code == b.status_code == 200 and x != y and bool(x) and bool(y)
          and a.headers.get("X-Trace-ID") == x and b.headers.get("X-Trace-ID") == y)
    return ok, f"dos trazas unicas y cabeceras coincidentes: {ok}"


def errores_sanitizados(cliente):
    token = "SECRETO_SINTETICO_B35"
    r = cliente.post("/consulta", json={"texto": token})
    with patch.object(logica, "responder", side_effect=RuntimeError(token)):
        fallo = cliente.post("/consulta", json={"pregunta": PREGUNTA})
    ok = (r.status_code == 422 and fallo.status_code == 500
          and r.json().get("codigo") == "entrada_invalida"
          and fallo.json().get("codigo") == "error_interno"
          and token not in r.text + fallo.text)
    return ok, f"HTTP {r.status_code}/{fallo.status_code}, sin eco de fixture: {ok}"


COMPROBACIONES = [
    ("DOC-1", "documentacion en /docs", docs_navegables),
    ("DOC-2", "campos documentados", campos_documentados),
    ("CA-01", "contrato HTTP propio (offline)", ca_01),
    ("CA-02", "pregunta vacia", ca_02),
    ("CA-03", "fuente y contenido (offline)", ca_03),
    ("CA-04", "abstencion de precio (offline)", ca_04),
    ("TEC-1", "inicio diferido", inicio_diferido),
    ("TEC-2", "trazas y cabeceras", trazas),
    ("TEC-3", "errores sanitizados", errores_sanitizados),
]


def ejecutar(comprobaciones):
    cumplidas = 0
    with patch.dict(os.environ, {"BOOKING_CORE_MODO": "offline"}):
        with TestClient(app, raise_server_exceptions=False) as cliente:
            for id_, descripcion, prueba in comprobaciones:
                try:
                    ok, evidencia = prueba(cliente)
                except Exception as error:
                    ok, evidencia = False, f"error: {type(error).__name__}"
                print(f"{'PASA ' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
                cumplidas += bool(ok)
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return cumplidas == len(comprobaciones)


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar(COMPROBACIONES) else 1)
