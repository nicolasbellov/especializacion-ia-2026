"""Seis pruebas oficiales adaptadas al contrato reforzado del ejecutor B42."""
from types import SimpleNamespace
from ejecutar_matriz import huella, motivos_de_falla

def respuesta(estado, texto, datos=None):
    return SimpleNamespace(status_code=estado, text=texto,
        headers={"content-type": "application/json"}, json=lambda: {} if datos is None else datos)

def test_cumple_cuando_estado_y_contenido_coinciden():
    assert motivos_de_falla({"estado": 200, "contiene": ["30 dias"]}, respuesta(200, "30 dias")) == []

def test_avisa_del_estado_distinto():
    assert motivos_de_falla({"estado": 422, "contiene": ["pedido_id"]}, respuesta(200, "pedido_id")) == [
        "estado 200, se esperaba 422"]

def test_avisa_de_lo_que_falta_y_de_lo_que_sobra():
    assert motivos_de_falla({"estado": 200, "contiene": ["a"], "no_contiene": ["b"]},
                           respuesta(200, "b")) == ["falta 'a'", "no debia aparecer 'b'"]

def test_compara_las_fuentes_cuando_se_piden():
    assert motivos_de_falla({"estado": 200, "fuentes": []},
                           respuesta(200, "", {"fuentes": ["manual.pdf"]})) == [
        "fuentes distintas de las esperadas"]

def test_contrato_los_motivos_son_una_lista_de_textos():
    for r in (respuesta(500, ""), respuesta(200, "x", {"fuentes": []})):
        motivos = motivos_de_falla({"estado": 200, "contiene": ["x"], "fuentes": []}, r)
        assert isinstance(motivos, list) and all(isinstance(m, str) for m in motivos)

def test_la_huella_cambia_si_cambia_un_escenario():
    uno = [{"id": "MP-01", "esperado": {"estado": 200}}]
    otro = [{"id": "MP-01", "esperado": {"estado": 201}}]
    assert huella(uno) == huella(list(uno)) and huella(uno) != huella(otro)
