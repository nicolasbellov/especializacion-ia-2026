"""Pruebas del oráculo B40; dobles de respuesta HTTP, sin conexión."""
from copy import deepcopy
from unittest.mock import Mock

from ejecutar_escenarios import evaluar, firma, huella_estable
from escenarios import ESCENARIOS


def respuesta(e, *, trace="demo", estado=None, cuerpo=None):
    r = Mock()
    r.status_code = e["estado"] if estado is None else estado
    r.headers = {"content-type": "application/json", "X-Trace-ID": trace}
    if cuerpo is None:
        cuerpo = {"estado": e.get("estado_funcional", "RESPONDIDA"),
                  "respuesta": " ".join(e["contiene"]), "fuentes": e.get("fuentes", []),
                  "trace_id": trace, "modo": "offline"}
    r.json.return_value = cuerpo
    return r


def test_escenarios_congelados():
    assert len(ESCENARIOS) == 13
    assert len({e["id"] for e in ESCENARIOS}) == 13
    assert {e["categoria"] for e in ESCENARIOS} == {
        "frecuente", "variante", "compuesta", "fuera de alcance", "sin mezcla", "error esperado"}
    assert sum(bool(e.get("brecha_mvp")) for e in ESCENARIOS) == 1


def test_oraculo_detecta_falta_de_texto_y_fuentes():
    e = deepcopy(ESCENARIOS[0])
    r = respuesta(e)
    assert evaluar(e, r)[0] == []
    e["contiene"] = ["inexistente"]
    assert evaluar(e, r)[0] == ["falta 'inexistente'"]
    r.json.return_value["fuentes"] = []
    assert len(evaluar(e, r)[0]) == 2


def test_http_422_y_detalle():
    e = ESCENARIOS[10]
    r = respuesta(e, cuerpo={"codigo": "entrada_invalida", "mensaje": "inválida",
                               "campos": [{"campo": "pregunta", "problema": e["problema"]}]})
    assert evaluar(e, r)[0] == []
    r.status_code = 400
    assert evaluar(e, r)[0] == ["HTTP 400, esperado 422"]


def test_agenda_no_se_aprueba_con_abstencion_200():
    e = ESCENARIOS[-1]
    r = respuesta(e, cuerpo={"estado": "SIN_EVIDENCIA", "respuesta": "no sé",
                              "fuentes": [], "modo": "offline", "trace_id": "demo"})
    motivos, _ = evaluar(e, r)
    assert "campo horarios esperado ['10:00', '11:00']" in motivos
    assert "campo simulado esperado True" in motivos
    r.json.return_value.update(horarios=["10:00", "11:00"], simulado=True)
    assert evaluar(e, r)[0]  # no basta añadir campos a una abstención
    r.json.return_value.update(estado="AGENDA_SIMULADA",
        respuesta="Horas ficticias disponibles: 10:00, 11:00. No confirma reservas reales.")
    assert evaluar(e, r)[0] == []
    r.json.return_value["simulado"] = 1
    assert len(evaluar(e, r)[0]) == 1
    r.json.return_value["simulado"] = True
    r.json.return_value["respuesta"] += " 12:00"
    assert evaluar(e, r)[0]


def test_firma_ignora_traza_y_latencia_pero_no_respuesta():
    a = {"respuesta": "A", "trace_id": "uno"}
    b = {"respuesta": "A", "trace_id": "dos"}
    assert huella_estable(a) == huella_estable(b)
    base = {"id": "E-01", "estado": 200, "motivos": [], "huella": huella_estable(a)}
    assert firma([dict(base, ms=1)]) == firma([dict(base, ms=99)])
    assert huella_estable(a) != huella_estable(dict(b, respuesta="B"))


def test_error_no_json_y_traza_inconsistente():
    e = ESCENARIOS[0]
    r = respuesta(e)
    r.headers["X-Trace-ID"] = "otra"
    assert evaluar(e, r)[0] == ["trace_id ausente o distinto de la cabecera"]
    r.json.side_effect = ValueError()
    assert evaluar(e, r)[0] == ["JSON no interpretable"]


def test_b40_controles_separados_de_base():
    from escenarios import CONTROLES
    assert [e["id"] for e in ESCENARIOS] == [f"E-{i:02d}" for i in range(1, 14)]
    assert [c["id"] for c in CONTROLES] == ["C-01", "C-02"]
    assert all(not c.get("brecha_mvp") for c in CONTROLES)


def test_b40_control_no_mezcla_y_abstencion():
    from escenarios import CONTROLES
    c1, c2 = CONTROLES
    r = respuesta(c1)
    assert evaluar(c1, r)[0] == []
    r.json.return_value["fuentes"] = ["03_reprogramacion.md", "04_cancelacion.md"]
    assert evaluar(c1, r)[0]
    r = respuesta(c2)
    assert evaluar(c2, r)[0] == []
    r.json.return_value["respuesta"] += " 15000 pesos"
    assert evaluar(c2, r)[0]
