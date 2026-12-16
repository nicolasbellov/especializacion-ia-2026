"""U3.7: las funciones puras del verificador del Gate 3.

Ninguna prueba ejecuta una fuente, que tardaria y dependeria del entorno:
los resultados son inventados.
"""
import re
from pathlib import Path

import registrar_ejecucion
import rubrica_gate3 as r
import verificar_gate3 as g

PESOS_DEL_CURSO = {"C1": 10, "C2": 25, "C3": 15, "C4": 15,
                   "C5": 10, "C6": 10, "C7": 5, "C8": 10}


def perfectos():
    """Todas las fuentes de la rubrica cumplidas, tambien la humana."""
    nombres = {f for c in r.CRITERIOS for f in c["fuentes"]}
    return {f: (5, 5) for f in nombres}


def puntaje(resultados):
    return sum(p for _, p, _ in g.puntuar(resultados))


def test_los_pesos_suman_cien_y_son_los_del_curso():
    assert {c["id"]: c["peso"] for c in r.CRITERIOS} == PESOS_DEL_CURSO
    assert sum(c["peso"] for c in r.CRITERIOS) == 100
    assert r.UMBRAL == 60


def test_son_cuatro_no_compensables_y_cinco_entregables():
    assert [nc["id"] for nc in r.NO_COMPENSABLES] == ["NC-1", "NC-2", "NC-3", "NC-4"]
    assert len(r.ENTREGABLES) == 5
    assert not g.entregables_que_faltan()


def test_toda_fuente_de_la_rubrica_tiene_orden_o_es_evidencia_humana():
    de_la_rubrica = {f for c in r.CRITERIOS for f in c["fuentes"]}
    de_la_rubrica |= {f for nc in r.NO_COMPENSABLES for f in nc["fuentes"]}
    assert de_la_rubrica == set(g.FUENTES) | set(g.EVIDENCIA_HUMANA)
    assert not set(g.FUENTES) & set(g.EVIDENCIA_HUMANA)
    assert set(g.CON_IMAGEN) | g.DE_PYTEST | set(g.TOPES) <= set(g.FUENTES)


def test_cada_orden_apunta_a_archivos_que_existen():
    ordenes = [orden for orden, _ in g.FUENTES.values()] + list(g.CON_IMAGEN.values())
    for orden in ordenes:
        assert orden[0] == g.PY
        archivos = [a for a in orden[1:] if a.endswith(".py")]
        assert archivos, orden
        for archivo in archivos:
            assert Path(archivo).is_file(), archivo


def test_la_evidencia_humana_no_tiene_un_verificador_escondido():
    # Si algun dia existe, deja de ser pendiente y pasa a ser una fuente.
    assert not Path("verificar_transferencia.py").exists()
    assert not Path("transferencia.py").exists()


def test_la_imagen_y_la_composicion_son_las_del_proyecto():
    compose = Path("compose.yaml").read_text(encoding="utf-8")
    assert f"image: {g.IMAGEN}" in compose
    assert g.DC is registrar_ejecucion.DC
    assert "compose.b40-offline.yaml" in g.DC


def test_lo_que_usa_docker_se_omite_sin_docker_y_va_al_final_con_el():
    sin, con = g.orden_de_ejecucion(False)
    assert con == ["stack", "compose", "ejecucion", "registro"]
    assert "secretos" in sin
    assert g.orden_de("secretos")[-1] == "--sin-imagen"
    sin, con = g.orden_de_ejecucion(True)
    assert con[0] == "stack" and set(con) == {
        "stack", "compose", "secretos", "ejecucion", "registro"}
    assert g.orden_de("secretos", True)[-1] == g.IMAGEN
    # la prueba en frio y la demo necesitan el puerto libre: van antes
    assert {"frio", "demo", "respaldo"} <= set(sin)
    assert sorted(sin + con) == sorted(g.FUENTES)


def test_las_fuentes_no_reciben_claves_ni_configuracion_de_proveedor(monkeypatch):
    monkeypatch.setenv("GEMINI_API_" + "KEY", "valor-de-prueba")
    monkeypatch.setenv("GOOGLE_API_" + "KEY", "valor-de-prueba")
    monkeypatch.setenv("GEMINI_MODEL", "otro")
    monkeypatch.setenv("BOOKING_CORE_MODO", "real")
    entorno = g.entorno()
    assert not [k for k in entorno if k.startswith(g.PROVEEDOR)]
    assert entorno["BOOKING_CORE_MODO"] == "offline"
    assert entorno["PERMITIR_RESPALDO"] == "0"
    assert entorno["PYTHON_DOTENV_DISABLED"] == "1"


def test_las_cifras_se_leen_de_cada_formato():
    assert g.leer_cifras("PASA X\n\n8 de 8 comprobaciones cumplidas", 0) == (8, 8)
    assert g.leer_cifras("6 de 7 reglas cumplidas", 1) == (6, 7)
    assert g.leer_cifras("4 de 5 pasos cumplidos; 5 ejecutados", 1) == (4, 5)
    assert g.leer_cifras("14 PASA, 3 LIMITE, 0 FALLA\n17 de 17 comprobaciones gestionadas", 0) == (17, 17)
    assert g.leer_cifras("sin cuenta", 0) == (1, 1)
    assert g.leer_cifras("sin cuenta", 3) == (0, 1)


def test_un_codigo_de_salida_malo_no_se_tapa_con_la_cuenta():
    assert g.leer_cifras("9 de 9 comprobaciones cumplidas\nrespaldo viejo", 1) == (9, 10)
    assert g.leer_cifras("700 passed, 3 skipped in 9.1s", 1, True) == (700, 701)


def test_las_cifras_de_pytest_no_cuentan_omitidas_ni_subtests():
    salida = "2 failed, 176 passed, 3 skipped, 92 subtests passed in 0.80s"
    assert g.leer_cifras(salida, 1, True) == (176, 178)
    assert g.leer_cifras("53 passed in 0.5s", 0, True) == (53, 53)
    assert g.leer_cifras("1 error in 0.1s", 2, True) == (0, 1)
    # una suite que no llego a correr no tiene cuenta: manda el codigo
    assert g.leer_cifras("SUITE GLOBAL NO ACREDITADA", 2, True) == (0, 1)


def test_la_primera_causa_explica_el_fallo():
    salida = ("PASA  GUION-4 riesgos\n"
              "FALLA GUION-5 cifras -> dice 157 pruebas y\n"
              "      hay 178\n"
              "PASA  GUION-6 tecnologias\n")
    assert g.primera_causa(salida, 1) == "GUION-5 cifras -> dice 157 pruebas y hay 178"
    bloqueada = "PASA DEC-6 x\nBLOQUEADA DEC-7 transferencia -> diferida\n6 de 7"
    assert g.primera_causa(bloqueada, 1).startswith("DEC-7 transferencia")
    assert g.primera_causa("todo bien\n", 0) == ""
    assert g.primera_causa("algo\nla ultima linea\n", 1) == "la ultima linea"


def test_un_intento_de_red_cuenta_como_una_comprobacion_fallida():
    assert g.ajustar_por_red(8, 8, "", 0) == (8, 8, "")
    cumplidas, total, causa = g.ajustar_por_red(8, 8, "", 2)
    assert (cumplidas, total) == (8, 9) and causa.endswith(": 2")
    assert g.ajustar_por_red(7, 8, "otra", 1)[:2] == (7, 8)


def test_con_todo_cumplido_son_cien_puntos():
    assert puntaje(perfectos()) == 100
    assert g.nota(100) == 7.0


def test_una_fuente_a_medias_resta_solo_su_parte():
    resultados = perfectos()
    resultados["readme"] = (4, 8)
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 5 * (0.5 + 1) / 2
    assert por_id["C1"] == 10


def test_un_criterio_sin_evidencia_vale_cero():
    resultados = {f: v for f, v in perfectos().items()
                  if f not in ("readme", "transferencia")}
    por_id = {c["id"]: p for c, p, _ in g.puntuar(resultados)}
    assert por_id["C7"] == 0


def test_la_evidencia_humana_pendiente_cuesta_su_parte_y_se_nombra():
    resultados = perfectos()
    resultados["transferencia"] = (0, 1)
    filas = {c["id"]: (p, e) for c, p, e in g.puntuar(resultados)}
    assert filas["C7"][0] == 2.5
    assert "transferencia 0/1 (humana, pendiente)" in filas["C7"][1]
    assert puntaje(resultados) == 97.5


def test_el_estado_de_una_fuente_distingue_omitir_fallar_y_esperar_a_una_persona():
    resultados = {"readme": (8, 8), "guion": (8, 9), "transferencia": (0, 1)}
    omitidas = ["stack"]
    assert g.estado_de("readme", resultados, omitidas) == "PASA"
    assert g.estado_de("guion", resultados, omitidas) == "FALLA"
    assert g.estado_de("stack", resultados, omitidas) == "OMITIDA"
    assert g.estado_de("transferencia", resultados, omitidas) == "HUMANA PENDIENTE"
    assert g.estado_de("frio", resultados, omitidas) == "SIN EJECUTAR"


def test_un_secreto_expuesto_no_se_compensa_con_el_resto():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-4"]
    assert puntaje(resultados) > 95
    assert g.decidir(puntaje(resultados), fallan, [])[0] == "NO APRUEBA"


def test_sin_evidencia_de_un_no_compensable_tambien_falla():
    resultados = perfectos()
    del resultados["secretos"]
    fallan = g.no_compensables_que_fallan(resultados)
    assert "sin evidencia" in fallan[0][1]
    # lo que solo confirma el evaluador no lo decide ningun programa
    assert "NC-3" not in [nc["id"] for nc, _ in fallan]
    assert [i for i, _ in g.confirma_el_evaluador()] == ["NC-3", "NC-4"]


def test_un_endpoint_roto_no_se_compensa_aunque_el_puntaje_alcance():
    resultados = perfectos()
    resultados["servicio"] = (8, 9)
    resultados["frio"] = (4, 5)
    fallan = g.no_compensables_que_fallan(resultados)
    assert [nc["id"] for nc, _ in fallan] == ["NC-1", "NC-2"]
    assert fallan[0][1] == "falla frio"
    assert g.decidir(puntaje(resultados), fallan, [])[0] == "NO APRUEBA"


def test_la_decision_sigue_su_orden():
    nc = [(r.NO_COMPENSABLES[0], "falla frio")]
    assert g.decidir(99.0, nc, ["stack"]) == (
        "NO APRUEBA", "un criterio no compensable falla")
    assert g.decidir(59.9, [], [])[0] == "NO APRUEBA"
    assert g.decidir(59.9, [], ["stack"])[0] == "NO APRUEBA"
    assert g.decidir(60.0, [], [])[0] == "APRUEBA"


def test_sin_docker_nunca_aprueba():
    veredicto, motivo = g.decidir(100.0, [], ["stack", "ejecucion"])
    assert veredicto == "PROVISIONAL"
    assert "Docker" in motivo and "stack, ejecucion" in motivo
    # si las fuentes de Docker ni siquiera estan, el no compensable falla
    sin_contenedores = {f: v for f, v in perfectos().items()
                        if f not in ("frio", "demo", "stack", "ejecucion")}
    fallan = g.no_compensables_que_fallan(sin_contenedores)
    assert [nc["id"] for nc, _ in fallan] == ["NC-1"]


def test_un_respaldo_viejo_deja_el_resultado_en_provisional():
    veredicto, motivo = g.decidir(99.6, [], [], False)
    assert veredicto == "PROVISIONAL" and "respaldo" in motivo
    assert g.decidir(40.0, [], [], False)[0] == "NO APRUEBA"


def test_aprobar_no_se_presenta_como_aprobacion_academica():
    veredicto, motivo = g.decidir(96.8, [], [])
    assert veredicto == "APRUEBA"
    assert "no aprobacion academica" in motivo
    assert any("aprobacion academica" in l for l in g.LIMITES_DEL_INFORME)


def test_la_nota_usa_sesenta_por_ciento_de_exigencia():
    assert g.nota(0) == 1.0
    assert g.nota(60) == 4.0
    assert g.nota(80) == 5.5
    assert g.nota(100) == 7.0
    assert round(g.nota(30), 2) == 2.5


def test_la_huella_cambia_con_la_evidencia_y_no_con_el_orden():
    a = {"readme": (8, 8), "guion": (9, 9)}
    b = {"guion": (9, 9), "readme": (8, 8)}
    assert g.huella(a) == g.huella(b)
    assert g.huella(a) != g.huella({"readme": (7, 8), "guion": (9, 9)})


def informe_de(resultados, omitidas=(), causas=None, modo="con Docker"):
    filas = g.puntuar(resultados)
    total = sum(p for _, p, _ in filas)
    fallan = g.no_compensables_que_fallan(resultados)
    veredicto = g.decidir(total, fallan, list(omitidas))
    return g.informe(modo, resultados, filas, total, fallan, veredicto,
                     omitidas, causas or {}, "abc123 (sin cambios versionados)")


def test_el_informe_tiene_sus_secciones_y_dice_lo_que_no_demuestra():
    resultados = perfectos()
    resultados["transferencia"] = (0, 1)
    resultados["decisiones"] = (6, 7)
    texto = informe_de(resultados, causas={"decisiones": "DEC-7 | bloqueada"})
    titulos = re.findall(r"^## (.+)$", texto, re.M)
    assert titulos == [
        "Criterios", "No compensables", "Lo que confirma el evaluador",
        "Fuentes", "Evidencia pendiente", "Entregables",
        "Lo que este informe no demuestra",
    ]
    assert "No es la aprobacion academica del Gate" in texto
    assert "Resultado automatico: APRUEBA" in texto
    assert "Commit evaluado: abc123 (sin cambios versionados)" in texto
    assert "| decisiones | FALLA | 6 de 7 | DEC-7 / bloqueada |" in texto
    assert "| transferencia | HUMANA PENDIENTE | 0 de 1 |" in texto
    assert "| NC-3 | La demo se ejecuta en vivo" in texto
    assert "lo confirma el evaluador" in texto
    for pendiente in ("DEC-7", "CA-07", "CA-09"):
        assert f"- {pendiente}:" in texto
    for limite in g.LIMITES_DEL_INFORME:
        assert f"- {limite}" in texto


def test_el_informe_sin_docker_nombra_lo_omitido_y_no_aprueba():
    resultados = {f: v for f, v in perfectos().items()
                  if f not in ("stack", "compose", "ejecucion", "registro")}
    omitidas = ["stack", "compose", "ejecucion", "registro"]
    texto = informe_de(resultados, omitidas, modo="sin Docker")
    assert "Modo: sin Docker" in texto
    assert "Resultado automatico: PROVISIONAL" in texto
    assert "| stack | OMITIDA | - | - |" in texto
    assert "Resultado automatico: APRUEBA" not in texto


def test_un_no_compensable_roto_aparece_en_el_informe():
    resultados = perfectos()
    resultados["secretos"] = (4, 5)
    texto = informe_de(resultados)
    assert "| NC-4 | Sin credenciales ni datos reales en el repositorio ni en el corpus | falla secretos |" in texto
    assert "Resultado automatico: NO APRUEBA" in texto


def test_una_opcion_desconocida_no_evalua_nada(capsys):
    assert g.main(["--otra"]) == 1
    assert "uso:" in capsys.readouterr().out
