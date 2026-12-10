"""Tabla compartida B36. Independiente de FastAPI y del transporte."""
PREGUNTA = "¿Qué verificaciones y confirmación se requieren para modificar una cita?"
PRECIO = "¿Cuál es el precio vigente hoy de un corte en AES Barber?"
LARGA = "a" * 2001
VALIDA = {"estado": "RESPONDIDA", "fuentes": ["03_reprogramacion.md"], "modo": "offline"}
ABSTENCION = {"estado": "SIN_EVIDENCIA", "fuentes": [], "modo": "offline"}


def invalido(id_, descripcion, problema, campo="pregunta", **entrada):
    return {"id": id_, "descripcion": descripcion, "metodo": "POST",
            "ruta": "/consulta", "estado": 422, "contiene": problema,
            "esperado": {"codigo": "entrada_invalida"},
            "campo": campo, **entrada}


CASOS = [
    {"id": "V-01", "descripcion": "CA-01/CA-03: consulta fundamentada offline", "metodo": "POST",
     "ruta": "/consulta", "json": {"pregunta": PREGUNTA}, "estado": 200,
     "contiene": "03_reprogramacion.md", "esperado": VALIDA},
    {"id": "V-02", "descripcion": "CA-04: precio sin evidencia offline", "metodo": "POST",
     "ruta": "/consulta", "json": {"pregunta": PRECIO}, "estado": 200,
     "contiene": "Consulta al personal de la barbería", "esperado": ABSTENCION},
    {"id": "V-03", "descripcion": "consulta con espacios exteriores", "metodo": "POST",
     "ruta": "/consulta", "json": {"pregunta": "  " + PREGUNTA + "  "}, "estado": 200,
     "contiene": "03_reprogramacion.md", "esperado": VALIDA},
    {"id": "V-04", "descripcion": "salud", "metodo": "GET", "ruta": "/salud",
     "estado": 200, "contiene": "ok", "esperado": {"estado": "ok"}},
    invalido("I-01", "falta pregunta", "Campo obligatorio.", json={}),
    invalido("I-02", "CA-02: pregunta vacia", "Debe contener al menos 1 caracter.",
             json={"pregunta": ""}),
    invalido("I-03", "Complemento CA-02: pregunta solo espacios", "Debe contener al menos 1 caracter.",
             json={"pregunta": "   "}),
    invalido("I-04", "2001 caracteres", "Debe contener como maximo 2000 caracteres.",
             json={"pregunta": LARGA}),
    invalido("I-05", "tipo incorrecto", "Debe ser texto.", json={"pregunta": 123}),
    invalido("I-06", "JSON malformado", "JSON invalido.", campo="cuerpo",
             contenido='{"pregunta": '),
    invalido("I-07", "campo adicional", "No se admiten campos adicionales.", campo="cuerpo",
             json={"pregunta": "hola", "extra": "fixture"}),
    invalido("I-08", "cuerpo no objeto", "Se espera un objeto JSON.", campo="cuerpo",
             json=["hola"]),
    {"id": "I-09", "descripcion": "metodo no permitido", "metodo": "GET",
     "ruta": "/consulta", "estado": 405, "contiene": "metodo_no_permitido",
     "esperado": {"codigo": "metodo_no_permitido"}, "allow": "POST"},
    {"id": "I-10", "descripcion": "ruta inexistente", "metodo": "GET",
     "ruta": "/ruta-inexistente", "estado": 404, "contiene": "no_encontrado",
     "esperado": {"codigo": "no_encontrado"}},
    invalido("I-11", "Content-Type de formulario", "Se espera un objeto JSON.",
             campo="cuerpo", contenido='{"pregunta":"hola"}',
             content_type="application/x-www-form-urlencoded"),
]


def ejecutar_caso(cliente, caso):
    """Envia el mismo caso mediante TestClient o cliente HTTP real."""
    if "contenido" in caso:
        r = cliente.request(caso["metodo"], caso["ruta"],
                            content=caso["contenido"].encode("utf-8"),
                            headers={"Content-Type": caso.get("content_type", "application/json")})
    elif "json" in caso:
        r = cliente.request(caso["metodo"], caso["ruta"], json=caso["json"])
    else:
        r = cliente.request(caso["metodo"], caso["ruta"])
    ok = r.status_code == caso["estado"] and caso["contiene"] in r.text
    ok = ok and r.headers.get("content-type", "").split(";")[0].strip().lower() == "application/json"
    try:
        d = r.json()
    except ValueError:
        return False, r.status_code, r.text
    if not isinstance(d, dict):
        return False, r.status_code, r.text
    ok = ok and all(k in d and d[k] == v for k, v in caso["esperado"].items())
    if caso["estado"] == 422:
        campos = d.get("campos")
        ok = (ok and set(d) == {"codigo", "mensaje", "campos"}
              and isinstance(d.get("mensaje"), str) and bool(d["mensaje"])
              and isinstance(campos, list)
              and all(isinstance(c, dict) and set(c) == {"campo", "problema"} for c in campos)
              and any(c.get("campo") == caso["campo"] and c.get("problema") == caso["contiene"]
                      for c in campos))
    elif caso["estado"] in (404, 405):
        ok = ok and set(d) == {"codigo", "mensaje"} and isinstance(d.get("mensaje"), str) and bool(d["mensaje"])
    elif caso["ruta"] == "/consulta":
        ok = (ok and set(d) == {"estado", "respuesta", "fuentes", "trace_id", "modo"}
              and isinstance(d.get("respuesta"), str) and bool(d["respuesta"])
              and isinstance(d.get("trace_id"), str) and bool(d["trace_id"])
              and r.headers.get("X-Trace-ID") == d["trace_id"])
    elif caso["ruta"] == "/salud":
        ok = ok and salud_valida(d)
    if "allow" in caso:
        ok = ok and caso["allow"] in [m.strip() for m in r.headers.get("allow", "").split(",")]
    return bool(ok), r.status_code, r.text


def salud_valida(d):
    """Contrato 0.4: cuatro campos exactos, sin exponer el valor de la clave."""
    return (isinstance(d, dict)
            and set(d) == {"estado", "entorno", "modelo", "modelo_activo"}
            and d.get("modelo_activo") in ("simulado", "real", "respaldo")
            and d.get("estado") == "ok"
            and d.get("entorno") in ("desarrollo", "produccion")
            and d.get("modelo") in ("configurado", "sin clave"))
