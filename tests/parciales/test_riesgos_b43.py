"""Contrapruebas de reglas RIE; no editan documentos versionados."""
from copy import deepcopy
import riesgos
from verificar_riesgos import (estructura, residual_coherente, evidencia_ejecutada,
    limites_declarados, supervision, registro_vigente, resolver)

def copia():
    return deepcopy(riesgos.RIESGOS)

def test_rie1_rechaza_duplicado_y_booleano():
    m = copia()
    m[1]["id"] = m[0]["id"]
    m[0]["probabilidad"] = True
    assert not estructura(m)[0]
    assert estructura(copia())[0]

def test_rie2_mitigacion_sin_reduccion():
    m = copia()
    m[0]["residual"]["probabilidad"] = m[0]["probabilidad"]
    assert not residual_coherente(m)[0]
    assert residual_coherente(copia())[0]

def test_rie2_aceptado_no_reduce_ni_intercambia_componentes():
    m = copia()
    r = next(r for r in m if r["estado"] == "aceptada")
    r["residual"] = {"probabilidad": 2, "impacto": 3}
    assert not residual_coherente(m)[0]

def test_rie3_desconocida_y_limite_no_sustituyen_mitigacion():
    m = [copia()[0]]
    assert not evidencia_ejecutada(m, lambda _: "DESCONOCIDA")[0]
    assert not evidencia_ejecutada(m, lambda _: "LIMITE")[0]
    assert evidencia_ejecutada(m, lambda _: "PASA")[0]
    assert resolver("comando:orden_desconocida", None) == "DESCONOCIDA"

def test_rie3_aceptada_exige_limite():
    m = [next(r for r in copia() if r["estado"] == "aceptada")]
    assert evidencia_ejecutada(m, lambda _: "LIMITE")[0]
    assert not evidencia_ejecutada(m, lambda _: "PASA")[0]

def test_rie4_limite_sin_riesgo_o_no_reproducido():
    m = copia()
    assert limites_declarados(m, lambda _: "LIMITE")[0]
    assert not limites_declarados(m, lambda _: "FALLA")[0]
    m[0]["limites"] = []
    assert not limites_declarados(m, lambda _: "LIMITE")[0]

def test_rie5_alto_sin_supervision():
    m = copia()
    m[0]["supervision"] = ""
    assert not supervision(m)[0]
    assert supervision(copia())[0]

def test_rie6_registro_vigente_y_manipulado(tmp_path):
    m = copia()
    ruta = tmp_path / "matriz.md"
    riesgos.escribir_registro(m, ruta)
    assert registro_vigente(m, ruta)[0]
    m[0]["nota"] += " Cambio sintetico."
    assert not registro_vigente(m, ruta)[0]
    riesgos.escribir_registro(m, ruta)
    assert registro_vigente(m, ruta)[0]
    ruta.write_text(ruta.read_text(encoding="utf-8").replace("| parcial |", "| verificada |", 1), encoding="utf-8")
    assert not registro_vigente(m, ruta)[0]
