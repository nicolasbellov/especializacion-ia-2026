"""B45/L3: reglas del verificador y limite acreditado de la replica."""
from copy import deepcopy
import pytest
import verificar_decisiones as v


def test_decisiones_y_campos():
    d = v.leer_decisiones()
    assert len(d) >= 5
    assert d["D-01"]["Estado"] == "vigente"
    assert "LIM-01" in d["D-01"]["Costo"]
    assert v.decisiones_completas(d)[0]


def test_sin_costo():
    d = v.leer_decisiones()
    d["D-04"].pop("Costo")
    assert not v.decisiones_completas(d)[0]
    assert "Costo" in v.decisiones_completas(d)[1]


def test_tabla_origen_replica():
    f = v.leer_limitaciones()
    assert f["LIM-01"]["riesgo"] == "R-09"
    assert f["LIM-01"]["origen"] == "matriz_modelo:MP-08"


def test_todas_declaradas_registradas():
    ok, detalle = v.limitaciones_completas(v.leer_limitaciones())
    assert ok, detalle


def test_omitida_se_nombra():
    f = v.leer_limitaciones()
    f.pop("LIM-03")
    ok, detalle = v.limitaciones_completas(f)
    assert not ok and "ataques:A-07" in detalle


def test_limites_de_palabra():
    assert v.ID_D.findall("PED-1001 y D-03.") == ["D-03"]


def test_riesgo_debe_listar_origen(monkeypatch):
    m = deepcopy(v.riesgos.RIESGOS)
    next(r for r in m if r["id"] == "R-06")["limites"] = ["H-04"]
    monkeypatch.setattr(v.riesgos, "RIESGOS", m)
    ok, detalle = v.limitaciones_utiles(v.leer_limitaciones())
    assert not ok and "H-05" in detalle


def test_transferencia_diferida_no_aprueba(monkeypatch):
    monkeypatch.setattr(v, "transferencia", lambda: None)
    ok, detalle = v.transferencia_registrada(v.leer_limitaciones())
    assert not ok and "BLOQUEADA" in detalle


def test_riesgo_replica_no_confunde_matriz_capstone():
    f = v.leer_limitaciones()
    f["LIM-01"]["origen"] = "matriz_pruebas:MP-08"
    ok, detalle = v.limitaciones_utiles(f)
    assert not ok and "replica B42" in detalle


def test_fila_mal_formada(tmp_path):
    p = tmp_path / "lim.md"
    p.write_text("| LIM-01 | falta | columna |", encoding="utf-8")
    with pytest.raises(ValueError, match="LIM-01"):
        v.leer_limitaciones(p)


def test_contrapruebas():
    assert v.contrapruebas() == 0


def test_lim_01_reproduce_limite_de_replica():
    # No ajustar el oraculo para convertir la limitacion en PASS funcional.
    from verificar_riesgos import resolver
    assert resolver("matriz_modelo:MP-08", None) == "LIMITE"
