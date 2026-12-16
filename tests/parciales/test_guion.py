"""U3.7: lo que mide cada regla del guion, incluida la que falla.

Cada prueba parte del guion real y le provoca un fallo. Las pruebas de las
cifras no ejecutan la suite del proyecto: se ejecutarian a si mismas sin fin,
asi que sustituyen pruebas_que_pasan por un numero.
"""
import re

import ensayo_demo
import medir_guion as m
import riesgos

TEXTO = m.GUION.read_text(encoding="utf-8")
DICE = int(re.search(r"(\d+)\s+pruebas", TEXTO).group(1))
MAYORES = sorted(
    r["id"] for r in riesgos.RIESGOS
    if riesgos.residual(r) == max(map(riesgos.residual, riesgos.RIESGOS))
)
# Por fragmentos: este archivo no debe parecer un secreto al escaner.
CLAVE_DE_EJEMPLO = "".join(("GEMINI_API_", "KEY", "=", "AI", "za", "x" * 35))


def test_el_guion_del_proyecto_cumple_las_reglas_baratas():
    for regla in (
        m.secciones_y_tiempo, m.palabras_por_seccion,
        m.identificadores, m.riesgos_mayores, m.tecnologias,
        m.diapositivas, m.demo_coincide, m.pendientes_y_secretos,
    ):
        ok, evidencia = regla(TEXTO)
        assert ok, evidencia


def test_son_nueve_reglas_y_la_ultima_busca_pendientes():
    assert [id_ for id_, _, _ in m.REGLAS] == [f"GUION-{n}" for n in range(1, 10)]
    assert m.REGLAS[7][2] is m.demo_coincide
    assert m.REGLAS[8][2] is m.pendientes_y_secretos


def test_una_seccion_que_no_cabe_en_su_tiempo_falla():
    largo = TEXTO.replace(
        "## 2. Arquitectura",
        "Otra frase de relleno. " * 12 + "\n\n## 2. Arquitectura",
    )
    ok, evidencia = m.palabras_por_seccion(largo)
    assert not ok
    assert "problema" in evidencia


def test_las_tablas_y_las_listas_no_cuentan_como_habla():
    cuerpo = "Una frase.\n\n- PASO-1 uno\n| a | b |\n```\ncodigo\n```\n"
    assert m.hablado(cuerpo) == "Una frase. codigo"
    assert m.palabras(m.hablado(m.cuerpo_de(TEXTO, "demo"))) < 20


def test_un_tiempo_que_no_suma_ocho_falla():
    ok, evidencia = m.secciones_y_tiempo(
        TEXTO.replace("## 2. Arquitectura (2 min)",
                      "## 2. Arquitectura (3 min)")
    )
    assert not ok
    assert "9" in evidencia


def test_una_seccion_ausente_o_fuera_de_orden_falla():
    ok, evidencia = m.secciones_y_tiempo(
        TEXTO.replace("## 5. Cierre (1 min)", "## Cierre")
    )
    assert not ok and "cierre" in evidencia
    girado = TEXTO.replace("## 1. Problema (1 min)", "## 1. Cierre (1 min)").replace(
        "## 5. Cierre (1 min)", "## 5. Problema (1 min)")
    ok, evidencia = m.secciones_y_tiempo(girado)
    assert not ok and "orden" in evidencia


def test_un_identificador_que_no_existe_falla():
    ok, evidencia = m.identificadores(TEXTO.replace("(D-07)", "(D-09)"))
    assert not ok
    assert "D-09 no existe" in evidencia


def test_una_observacion_de_transferencia_no_registrada_falla():
    # La transferencia humana B45/L2 no se realizo: no hay T-nn que citar.
    assert m.ids_existentes()["T"] == set()
    ok, evidencia = m.identificadores(
        TEXTO.replace("que no la sustituye.", "que no la sustituye (T-05).")
    )
    assert not ok
    assert "T-05 no existe" in evidencia


def test_ped_1001_no_se_confunde_con_un_identificador():
    assert m.citados("El pedido PED-1001 y la franja DEMO-CORTE.") == set()
    assert m.citados("Pendientes CA-07 y BC-02.") == {"CA-07"}


def test_cada_parte_cita_lo_que_le_corresponde():
    riesgos_sin_ids = re.sub(r"\(?LIM-\d{2}\)?", "", TEXTO)
    ok, evidencia = m.identificadores(riesgos_sin_ids)
    assert not ok and "riesgos no cita ningun LIM-" in evidencia
    ok, evidencia = m.identificadores(re.sub(r"\(D-\d{2}\)", "", TEXTO))
    assert not ok and "arquitectura no cita ningun D-" in evidencia


def test_callar_un_riesgo_mayor_falla_aunque_se_nombren_otros():
    assert MAYORES == ["R-01", "R-04", "R-06"]
    for callado in MAYORES:
        ok, evidencia = m.riesgos_mayores(TEXTO.replace(callado, "R-02"))
        assert not ok
        assert evidencia.endswith("no se nombra: " + callado)


def test_los_riesgos_mayores_se_leen_de_la_matriz(monkeypatch):
    subido = [dict(r) for r in riesgos.RIESGOS]
    for r in subido:
        if r["id"] == "R-08":
            r["residual"] = {"probabilidad": 5, "impacto": 5}
    monkeypatch.setattr(riesgos, "RIESGOS", subido)
    ok, evidencia = m.riesgos_mayores(TEXTO)
    assert not ok
    assert "residual 25" in evidencia and evidencia.endswith("R-08")


def test_una_cifra_vieja_falla(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE + 1)
    ok, evidencia = m.cifras(TEXTO)
    assert not ok
    assert f"dice {DICE} pruebas y hay {DICE + 1}" in evidencia


def test_las_cifras_vigentes_pasan(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE)
    ok, evidencia = m.cifras(TEXTO)
    assert ok, evidencia


def test_una_cifra_de_riesgos_falsa_falla(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: DICE)
    ok, evidencia = m.cifras(TEXTO.replace("9 riesgos", "8\nriesgos"))
    assert not ok
    assert "dice 8 riesgos y hay 9" in evidencia


def test_un_guion_sin_cifras_no_pasa_en_vacio():
    ok, _ = m.cifras("Un guion sin numeros.")
    assert not ok


def test_si_la_suite_no_se_acredita_la_cifra_no_se_da_por_buena(monkeypatch):
    monkeypatch.setattr(m, "pruebas_que_pasan", lambda: 0)
    ok, evidencia = m.cifras(TEXTO)
    assert not ok
    assert "no acredito" in evidencia


def test_una_tecnologia_que_no_esta_en_el_proyecto_falla():
    ok, evidencia = m.tecnologias(TEXTO + "\nLos turnos se guardan en Redis.\n")
    assert not ok
    assert evidencia.startswith("Redis no aparece")


def test_un_guion_sin_tecnologias_no_pasa_en_vacio():
    ok, _ = m.tecnologias("Un guion que no nombra herramientas.")
    assert not ok


def test_el_codigo_que_se_mira_no_incluye_entornos_ni_pruebas():
    rutas = list(m.archivos_de_codigo())
    assert rutas and not any(m.IGNORAR & set(r.parts) for r in rutas)
    assert not any(r.name == "medir_guion.py" for r in rutas)
    assert any(r.name == "Dockerfile" for r in rutas)


def test_mas_de_ocho_diapositivas_falla():
    filas = "".join(f"| {n} | Cierre | Relleno |\n" for n in (8, 9))
    ok, evidencia = m.diapositivas(TEXTO + filas)
    assert not ok
    assert "9 diapositivas y el maximo es 8" in evidencia


def test_una_parte_sin_diapositiva_falla():
    ok, evidencia = m.diapositivas(
        "\n".join(l for l in TEXTO.splitlines() if "| Demo |" not in l)
    )
    assert not ok
    assert evidencia.endswith("demo")


def test_un_pendiente_falla_y_la_palabra_todo_no():
    ok, evidencia = m.pendientes_y_secretos(TEXTO + "\n[completar] el cierre\n")
    assert not ok and "pendiente" in evidencia
    ok, _ = m.pendientes_y_secretos(TEXTO + "\nTODO: revisar\n")
    assert not ok
    ok, evidencia = m.pendientes_y_secretos(TEXTO + "\nEso es todo lo que hace.\n")
    assert ok, evidencia


def test_una_clave_de_ejemplo_falla_sin_mostrar_su_valor():
    n = len(TEXTO.splitlines()) + 1
    ok, evidencia = m.pendientes_y_secretos(TEXTO + CLAVE_DE_EJEMPLO + "\n")
    assert not ok
    assert f"linea {n}: clave" in evidencia
    assert "x" * 35 not in evidencia


def test_un_paso_que_no_coincide_falla():
    ok, evidencia = m.demo_coincide(
        TEXTO.replace("- PASO-3 La agenda ficticia",
                      "- PASO-3 El estado de un pedido")
    )
    assert not ok
    assert "PASO-3 dice 'El estado de un pedido'" in evidencia


def test_un_paso_de_menos_falla():
    sin_ultimo = "\n".join(
        l for l in TEXTO.splitlines() if not l.startswith("- PASO-7")
    )
    ok, evidencia = m.demo_coincide(sin_ultimo)
    assert not ok
    assert f"el guion lista 6 pasos y la demo tiene {len(ensayo_demo.PASOS)}" in evidencia


def test_un_guion_sin_pasos_falla():
    ok, evidencia = m.demo_coincide(TEXTO.replace("- PASO-", "- "))
    assert not ok
    assert "no lista pasos" in evidencia


def test_los_titulos_coinciden_sin_contar_mayusculas_ni_tildes():
    ok, evidencia = m.demo_coincide(
        TEXTO.replace("- PASO-6 Una limitación a la vista",
                      "- PASO-6 UNA LIMITACION A LA VISTA")
    )
    assert ok, evidencia
