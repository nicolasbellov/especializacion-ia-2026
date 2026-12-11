"""Regresiones focales: no llaman al proveedor ni abren red externa."""
from copy import deepcopy
from ejecutar_matriz import abrir_cliente, ejecutar, huella, escribir_registro
from matriz_modelo import fase
from practicas.u3_5.modelo_soporte import crear_app, recuperar

def test_tilde_descompuesta_detecta_defecto_y_regresion():
    a = "Cuanto tarda el envi\u0301o?"
    b = "Cuanto tarda el env\u00edo?"
    assert a != b
    assert recuperar(a, False) == [] and recuperar(b, False)
    assert recuperar(a) == recuperar(b) != []

def test_progresion_y_conservacion_de_falla():
    for nombre, corregido, ids in [
        ("inicial", False, ["MP-07", "MP-08", "MP-09"]),
        ("expectativa", False, ["MP-07", "MP-08"]),
        ("corregida", True, ["MP-08"]),
        ("final", True, ["MP-08"]),
    ]:
        with abrir_cliente(app=crear_app(corregido)) as c:
            r = ejecutar(c, fase(nombre))
        assert [x["id"] for x in r if x["resultado"] == "FALLA"] == ids

def test_oraculo_detecta_estado_texto_y_fuentes():
    m = [deepcopy(fase("final")[0])]
    m[0]["esperado"].update(estado=422, contiene=["texto imposible"], fuentes=[])
    with abrir_cliente(app=crear_app()) as c:
        r = ejecutar(c, m)
    assert r[0]["resultado"] == "FALLA" and len(r[0]["motivos"]) == 3

def test_huella_y_registro(tmp_path):
    m = fase("final")
    mod = deepcopy(m)
    mod[0]["escenario"] += " cambio"
    assert huella(m) != huella(mod)
    with abrir_cliente(app=crear_app()) as c:
        r = ejecutar(c, m)
    ruta = tmp_path / "matriz.md"
    escribir_registro(r, m, ruta)
    texto = ruta.read_text(encoding="utf-8")
    assert "8 de 9 cumplidos" in texto and huella(m) in texto
    assert "FALLA | limitacion:" in texto
    assert "PASA | defecto:" in texto and "PASA | expectativa:" in texto
