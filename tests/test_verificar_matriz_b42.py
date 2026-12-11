"""Contrapruebas MAT: la evidencia no puede pasar con fallas abiertas."""
from copy import deepcopy
from matriz_pruebas import MATRIZ
from ejecutar_matriz import escribir_registro
from verificar_matriz import (estructura, esperado_verificable, trazabilidad,
    registro_vigente, clasificadas, sin_errores_5xx)

def test_mat1_detecta_ausencia_de_bordes():
    m = deepcopy(MATRIZ)
    for e in m:
        if e["tipo"] == "borde":
            e["tipo"] = "valido"
    assert estructura(MATRIZ)[0] and not estructura(m)[0]

def test_mat2_detecta_solo_estado():
    m = deepcopy(MATRIZ)
    m[0]["esperado"] = {"estado": 200}
    assert esperado_verificable(MATRIZ)[0] and not esperado_verificable(m)[0]

def test_mat3_detecta_codigo_falso_y_rf_sin_cobertura():
    m = deepcopy(MATRIZ)
    for e in m:
        e["cubre"] = ["RF-99" if c == "RF-04" else c for c in e["cubre"]]
    ok, detalle = trazabilidad(m)
    assert trazabilidad(MATRIZ)[0] and not ok
    assert "RF-99" in detalle and "RF-04" in detalle

def resultados(m):
    return [dict(id=e["id"], tipo=e["tipo"], estado=e["esperado"]["estado"],
                 ms=0, resultado="PASA", motivos=[], hallazgo=e.get("hallazgo")) for e in m]

def test_mat4_detecta_registro_obsoleto_y_regenerado(tmp_path):
    m = deepcopy(MATRIZ)
    ruta = tmp_path / "matriz.md"
    escribir_registro(resultados(m), m, ruta)
    assert registro_vigente(m, ruta, resultados(m))[0]
    m[0]["escenario"] += " cambio"
    assert not registro_vigente(m, ruta)[0]
    escribir_registro(resultados(m), m, ruta)
    assert registro_vigente(m, ruta, resultados(m))[0]

def test_mat4_detecta_tabla_manipulada_con_huella_valida(tmp_path):
    ruta = tmp_path / "matriz.md"
    r = resultados(MATRIZ)
    escribir_registro(r, MATRIZ, ruta)
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("| PASA |", "| FALLA |", 1), encoding="utf-8")
    assert not registro_vigente(MATRIZ, ruta, r)[0]

def test_mat5_detecta_falla_abierta_y_acepta_limitacion_documentada():
    r = resultados(MATRIZ)
    r[0].update(resultado="FALLA", hallazgo=None)
    assert not clasificadas(r)[0]
    r[0]["hallazgo"] = {"clasificacion": "defecto", "decision": "Pendiente de correccion y pruebas"}
    assert not clasificadas(r)[0]
    r[0]["hallazgo"] = {"clasificacion": "limitacion", "decision": "Limitacion sintetica para probar el verificador"}
    assert clasificadas(r)[0]

def test_mat5_rechaza_entorno_aunque_se_declare_limitacion():
    r = resultados(MATRIZ)
    r[0].update(estado=0, resultado="FALLA", hallazgo={
        "clasificacion": "limitacion", "decision": "No se puede aceptar la ausencia de respuesta"})
    assert not clasificadas(r)[0]

def test_mat6_detecta_500():
    r = resultados(MATRIZ)
    assert sin_errores_5xx(r)[0]
    r[0]["estado"] = 500
    assert not sin_errores_5xx(r)[0]
