"""Contrapruebas del verificador EJE, sin red ni edición de archivos originales."""
from copy import deepcopy

import verificar_ejecucion as ve
from escenarios import ESCENARIOS, CONTROLES, ESCENARIOS_ENTREGA


def resultados():
    return [
        dict(id=e["id"], estado=e["estado"], motivos=[], huella=e["id"])
        for e in ESCENARIOS_ENTREGA
    ]


def test_conjunto_entrega_preserva_expectativas():
    assert len(ESCENARIOS_ENTREGA) == 15
    assert ve.escenarios_completos(ESCENARIOS_ENTREGA)[0]
    assert ESCENARIOS_ENTREGA[:13] == ESCENARIOS
    for original, control in zip(CONTROLES, ESCENARIOS_ENTREGA[13:]):
        assert dict(original, categoria="control") == control


def test_eje1_detecta_duplicado_y_control_ausente():
    copia = deepcopy(ESCENARIOS_ENTREGA)
    copia[-1]["id"] = copia[0]["id"]
    for e in copia:
        if e["categoria"] == "control":
            e["categoria"] = "variante"
    ok, motivo = ve.escenarios_completos(copia)
    assert not ok and "repetidos" in motivo and "control" in motivo


def test_eje2_bitacora_real_y_fila_invalida():
    filas = ve.filas_de_la_bitacora(ve.BITACORA)
    assert ve.bitacora_completa(filas)[0]
    copia = deepcopy(filas)
    copia[1]["Después"] = ""
    assert not ve.bitacora_completa(copia)[0]
    copia = deepcopy(filas)
    copia[0]["Antes"] = "20 de 12"
    assert not ve.bitacora_completa(copia)[0]


def test_eje4_no_ignora_agenda():
    rs = resultados()
    rs[12]["motivos"] = ["agenda pendiente"]
    assert not ve.escenarios_cumplen(rs)[0]
    assert "E-13" in ve.escenarios_cumplen(rs)[1]


def test_eje5_coherencia_y_regresion():
    rs = resultados()
    rs[12]["motivos"] = ["agenda pendiente"]
    filas = [dict(Decisión="conservar", Después="14 de 15")]
    assert ve.repetible_y_coherente(rs, deepcopy(rs), filas)[0]
    assert not ve.repetible_y_coherente(rs, rs, [dict(Decisión="conservar", Después="15 de 15")])[0]
    copia = deepcopy(rs)
    copia[5]["motivos"] = ["fuentes incorrectas"]
    assert not ve.repetible_y_coherente(rs, copia, filas)[0]
    assert not ve.escenarios_cumplen(copia)[0]
    assert not ve.repetible_y_coherente(copia, copia, filas)[0]


def test_eje3_corta_ejecucion_sin_http(monkeypatch, capsys):
    monkeypatch.setattr(ve, "solucion_responde", lambda: (False, "interfaz detenida"))
    def prohibido(*args):
        raise AssertionError("no se debe ejecutar escenario")
    monkeypatch.setattr(ve, "medir", prohibido)
    assert ve.ejecutar() is False
    salida = capsys.readouterr().out
    assert "FALLA EJE-3" in salida and "2 de 5" in salida
    assert "no ejecutados" in salida
